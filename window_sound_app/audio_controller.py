"""Audio session control logic."""

from __future__ import annotations

import atexit
import math
import time

import psutil
from pycaw.pycaw import AudioUtilities

from .config_store import ConfigStore
from .constants import CURVE_LABELS, REFRESH_AUDIO_SECONDS
from .models import ProcessSnapshot, SessionBinding, SessionSnapshot, WindowInfo
from .window_tracker import WindowTracker


class AudioPanController:
    """音声セッションとウィンドウ位置を結びつけてパン制御する。"""

    CURVE_LABELS = CURVE_LABELS

    def __init__(self, store: ConfigStore) -> None:
        """設定ストアを受け取り、セッション制御の初期状態を作る。"""
        self.store = store
        self.bindings: dict[str, SessionBinding] = {}
        self.snapshots: dict[str, ProcessSnapshot] = {}
        self.last_audio_refresh = 0.0
        self.restore_on_exit = True
        self.virtual_bounds: tuple[int, int, int, int] = WindowTracker.get_virtual_screen_bounds()
        self.session_window_history: dict[str, int] = {}
        atexit.register(self.restore_all_sessions)

    def _is_session_active(self, session: object) -> bool:
        """現在再生中として扱う音声セッションかどうかを返す。"""
        return getattr(session, "State", None) == 1

    def refresh_sessions(self) -> None:
        """現在有効な音声セッション一覧を再構築する。"""
        current: dict[str, SessionBinding] = {}
        for session in AudioUtilities.GetAllSessions():
            pid = getattr(session, "ProcessId", 0)
            if not pid or not self._is_session_active(session):
                continue

            process = getattr(session, "Process", None)
            process_name = process.name() if process is not None else f"pid-{pid}"
            self.store.get(process_name)

            try:
                simple_volume = session.SimpleAudioVolume
                channel_volume = session.channelAudioVolume()
                channel_count = int(channel_volume.GetChannelCount())
            except Exception:
                continue
            if channel_count < 2:
                continue

            instance_id = session.InstanceIdentifier or f"{process_name}:{pid}"
            existing = self.bindings.get(instance_id)
            if existing and existing.channel_count == channel_count:
                binding = existing
                binding.process_name = process_name
                binding.pid = pid
                binding.session = session
                binding.simple_volume = simple_volume
                binding.channel_volume = channel_volume
            else:
                try:
                    base_levels = [float(channel_volume.GetChannelVolume(index)) for index in range(channel_count)]
                except Exception:
                    continue
                binding = SessionBinding(
                    instance_id=instance_id,
                    process_name=process_name,
                    pid=pid,
                    session=session,
                    simple_volume=simple_volume,
                    channel_volume=channel_volume,
                    channel_count=channel_count,
                    base_levels=base_levels,
                )
            current[instance_id] = binding

        self.bindings = current
        self.snapshots = {}
        self.last_audio_refresh = time.monotonic()

    def maybe_refresh_sessions(self) -> None:
        """一定間隔が過ぎていればセッション一覧を更新する。"""
        if time.monotonic() - self.last_audio_refresh >= REFRESH_AUDIO_SECONDS:
            self.refresh_sessions()

    def compute_pan(self, raw_pan: float, config) -> float:
        """自動追従や手動値、補正値を考慮して最終パン値を返す。"""
        base_pan = raw_pan + config.bias if config.auto_pan else config.manual_pan
        return max(-1.0, min(1.0, base_pan * config.strength))

    def build_gains(self, pan: float, curve: str) -> tuple[float, float]:
        """パン値から左右チャンネルのゲインを計算する。"""
        if curve == "linear":
            left = (1.0 - pan) / 2.0
            right = (1.0 + pan) / 2.0
        elif curve == "smoothstep":
            t = (pan + 1.0) / 2.0
            smooth = t * t * (3.0 - (2.0 * t))
            left = 1.0 - smooth
            right = smooth
        else:
            theta = (pan + 1.0) * (math.pi / 4.0)
            left = math.cos(theta)
            right = math.sin(theta)
        return max(0.0, min(1.0, left)), max(0.0, min(1.0, right))

    def _get_pid_candidates(self, pid: int) -> list[int]:
        """音声 PID と、その親プロセス候補を近い順に返す。"""
        try:
            process = psutil.Process(pid)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return [pid]

        candidates: list[int] = []
        seen: set[int] = set()
        current: psutil.Process | None = process
        for _ in range(6):
            if current is None:
                break
            if current.pid not in seen:
                seen.add(current.pid)
                candidates.append(current.pid)
            try:
                current = current.parent()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                break
        return candidates or [pid]

    def _score_window_candidate(
        self,
        candidate: WindowInfo,
        audio_pid: int,
        matched_pid: int,
        previous_hwnd: int | None,
    ) -> float:
        """候補ウィンドウの妥当性をスコア化する。"""
        area = max(1, (candidate.rect[2] - candidate.rect[0]) * (candidate.rect[3] - candidate.rect[1]))
        score = 0.0
        if previous_hwnd is not None and candidate.hwnd == previous_hwnd:
            score += 10000.0
        if candidate.is_foreground:
            score += 2000.0
        if matched_pid == audio_pid:
            score += 800.0
        elif matched_pid != candidate.pid:
            score += 200.0
        if candidate.title:
            score += 300.0
        score += max(0.0, 200.0 - candidate.z_order)
        score += min(area / 10000.0, 200.0)
        return score

    def _resolve_window_for_session(
        self,
        binding: SessionBinding,
        windows_by_pid: dict[int, list[WindowInfo]],
    ) -> tuple[WindowInfo | None, int]:
        """セッションに最も対応していそうなウィンドウを選ぶ。"""
        candidates: list[tuple[WindowInfo, int]] = []
        for candidate_pid in self._get_pid_candidates(binding.pid):
            for window in windows_by_pid.get(candidate_pid, []):
                candidates.append((window, candidate_pid))
        if not candidates:
            return None, binding.pid

        previous_hwnd = self.session_window_history.get(binding.instance_id)
        best_window: WindowInfo | None = None
        best_pid = binding.pid
        best_score = float("-inf")
        for window, matched_pid in candidates:
            score = self._score_window_candidate(window, binding.pid, matched_pid, previous_hwnd)
            if score > best_score:
                best_window = window
                best_pid = matched_pid
                best_score = score
        if best_window is not None:
            self.session_window_history[binding.instance_id] = best_window.hwnd
        return best_window, best_pid

    def _window_pan_for_binding(
        self,
        binding: SessionBinding,
        windows_by_pid: dict[int, list[WindowInfo]],
        virtual_bounds: tuple[int, int, int, int],
    ) -> tuple[float, str, WindowInfo | None]:
        """指定セッションのウィンドウ位置をパン値へ変換して返す。"""
        left, _top, right, _bottom = virtual_bounds
        width = max(1, right - left)
        window, resolved_pid = self._resolve_window_for_session(binding, windows_by_pid)
        if window is None:
            return 0.0, "ウィンドウなし", None
        normalized = ((window.center_x - left) / width) * 2.0 - 1.0
        pan = max(-1.0, min(1.0, normalized))
        title = window.title or f"無題ウィンドウ ({window.class_name})"
        if resolved_pid != binding.pid:
            title = f"{title} / 親PID参照"
        return pan, title, window

    def _apply_to_binding(self, binding: SessionBinding, left_gain: float, right_gain: float) -> None:
        """計算した左右ゲインを実際の音声セッションへ反映する。"""
        levels: list[float] = []
        for index, base in enumerate(binding.base_levels):
            gain = left_gain if index == 0 else right_gain if index == 1 else (left_gain + right_gain) / 2.0
            levels.append(max(0.0, min(1.0, base * gain)))

        rounded = tuple(round(level, 4) for level in levels)
        if binding.last_applied == rounded:
            return
        for index, level in enumerate(levels):
            binding.channel_volume.SetChannelVolume(index, level, None)
        binding.last_applied = rounded

    def update(self) -> None:
        """ウィンドウ位置をもとに全セッションのパンを更新する。"""
        self.maybe_refresh_sessions()
        windows_by_pid = WindowTracker.enumerate_windows()
        self.virtual_bounds = WindowTracker.get_virtual_screen_bounds()

        snapshots: dict[str, ProcessSnapshot] = {}
        for binding in self.bindings.values():
            config = self.store.get(binding.process_name)
            raw_pan, window_title, resolved_window = self._window_pan_for_binding(binding, windows_by_pid, self.virtual_bounds)
            final_pan = self.compute_pan(raw_pan, config)
            left_gain, right_gain = self.build_gains(final_pan, config.curve)
            try:
                self._apply_to_binding(binding, left_gain, right_gain)
            except Exception:
                continue

            snapshot = snapshots.setdefault(binding.process_name, ProcessSnapshot(process_name=binding.process_name))
            snapshot.session_count += 1
            snapshot.session_pans[binding.pid] = final_pan
            snapshot.window_summary = window_title
            snapshot.auto_pan = config.auto_pan
            if resolved_window is not None:
                snapshot.window_rect = resolved_window.rect
            snapshot.sessions.append(
                SessionSnapshot(
                    session_id=binding.instance_id,
                    pid=binding.pid,
                    title=window_title,
                    pan=final_pan,
                    muted=bool(binding.simple_volume.GetMute()),
                    window_rect=resolved_window.rect if resolved_window is not None else None,
                )
            )

        for snapshot in snapshots.values():
            snapshot.pid_count = len(snapshot.session_pans)
            if snapshot.session_pans:
                snapshot.current_pan = sum(snapshot.session_pans.values()) / len(snapshot.session_pans)
            snapshot.sessions.sort(key=lambda item: (item.title, item.pid, item.session_id))
        self.snapshots = dict(sorted(snapshots.items()))

    def restore_all_sessions(self) -> None:
        """終了時に保持していた元のチャンネル音量へ戻す。"""
        if not self.restore_on_exit:
            return
        for binding in self.bindings.values():
            try:
                for index, level in enumerate(binding.base_levels):
                    binding.channel_volume.SetChannelVolume(index, level, None)
            except Exception:
                continue

    def set_session_mute(self, session_id: str, muted: bool) -> None:
        """指定セッションのミュート状態を切り替える。"""
        binding = self.bindings.get(session_id)
        if binding is not None:
            binding.simple_volume.SetMute(1 if muted else 0, None)
