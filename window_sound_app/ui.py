"""Tkinter UI for the Window Sound app."""

from __future__ import annotations

import time
import tkinter as tk
from tkinter import ttk
from typing import Callable

from .audio_controller import AudioPanController
from .config_store import ConfigStore
from .constants import CONFIG_PATH, FLUENT_AUTO, FLUENT_BG, FLUENT_BORDER, FLUENT_MANUAL, FLUENT_MAP_BG, FLUENT_MAP_DESKTOP, FLUENT_TEXT, REFRESH_UI_MS
from .models import AppConfig, ProcessSnapshot


class AppRow:
    """1 アプリ分の GUI 行と設定編集 UI を表す。"""

    LABEL_WIDTH = 12

    def __init__(self, parent: ttk.Frame, process_name: str, config: AppConfig, controller: AudioPanController, on_change: Callable[[], None]) -> None:
        """アプリ 1 件分の操作行を組み立てる。"""
        self.process_name = process_name
        self.config = config
        self.controller = controller
        self.on_change = on_change
        self.session_widgets: dict[str, tuple[ttk.Frame, tk.BooleanVar]] = {}

        self.frame = ttk.LabelFrame(parent, text=process_name, style="Card.TLabelframe")
        self.frame.columnconfigure(0, weight=1)

        self.status_var = tk.StringVar(value="音声セッションを待機中")
        self.pan_var = tk.StringVar(value="パン: 0")
        self.position_var = tk.StringVar(value="位置: -")

        self.auto_var = tk.BooleanVar(value=config.auto_pan)
        self.bias_var = tk.DoubleVar(value=config.bias * 100.0)
        self.strength_var = tk.DoubleVar(value=config.strength * 100.0)
        self.manual_var = tk.DoubleVar(value=config.manual_pan * 100.0)
        self.curve_var = tk.StringVar(value=AudioPanController.CURVE_LABELS.get(config.curve, "自然"))

        header = ttk.Frame(self.frame)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, textvariable=self.status_var, style="Status.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(header, textvariable=self.pan_var, style="Value.TLabel").grid(row=0, column=1, sticky="e", padx=(12, 0))
        ttk.Label(self.frame, textvariable=self.position_var, style="Mono.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 0))

        controls = ttk.Frame(self.frame, style="Surface.TFrame")
        controls.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        controls.columnconfigure(1, weight=1)
        ttk.Checkbutton(controls, text="ウィンドウ位置に自動追従", variable=self.auto_var, command=self._update_config).grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(controls, text="位置補正", width=self.LABEL_WIDTH, style="Surface.TLabel").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.bias_scale = ttk.Scale(controls, from_=-100, to=100, variable=self.bias_var, command=lambda _value: self._update_config())
        self.bias_scale.grid(row=1, column=1, sticky="ew", pady=(8, 0))
        ttk.Label(controls, text="効きの強さ", width=self.LABEL_WIDTH, style="Surface.TLabel").grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.strength_scale = ttk.Scale(controls, from_=0, to=200, variable=self.strength_var, command=lambda _value: self._update_config())
        self.strength_scale.grid(row=2, column=1, sticky="ew", pady=(8, 0))
        ttk.Label(controls, text="手動パン", width=self.LABEL_WIDTH, style="Surface.TLabel").grid(row=3, column=0, sticky="w", pady=(8, 0))
        self.manual_scale = ttk.Scale(controls, from_=-100, to=100, variable=self.manual_var, command=lambda _value: self._update_config())
        self.manual_scale.grid(row=3, column=1, sticky="ew", pady=(8, 0))
        ttk.Label(controls, text="変化カーブ", width=self.LABEL_WIDTH, style="Surface.TLabel").grid(row=4, column=0, sticky="w", pady=(8, 0))
        self.curve_box = ttk.Combobox(controls, state="readonly", values=list(AudioPanController.CURVE_LABELS.values()), textvariable=self.curve_var)
        self.curve_box.grid(row=4, column=1, sticky="ew", pady=(8, 0))
        self.curve_box.bind("<<ComboboxSelected>>", lambda _event: self._update_config())

        self.sessions_frame = ttk.Frame(self.frame, style="Surface.TFrame")
        self.sessions_frame.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self.sessions_frame.columnconfigure(0, weight=1)
        self._sync_enabled_state()

    def grid(self, **kwargs) -> None:
        """親レイアウトへ行全体を配置する。"""
        self.frame.grid(**kwargs)

    def destroy(self) -> None:
        """関連ウィジェットを破棄する。"""
        self.frame.destroy()

    def _sync_enabled_state(self) -> None:
        """自動追従の ON/OFF に応じて操作可能な項目を切り替える。"""
        auto_mode = self.auto_var.get()
        self.bias_scale.state(["!disabled"] if auto_mode else ["disabled"])
        self.manual_scale.state(["disabled"] if auto_mode else ["!disabled"])

    def _update_config(self) -> None:
        """GUI の値を AppConfig に反映して保存フックを呼ぶ。"""
        self.config.auto_pan = self.auto_var.get()
        self.config.bias = self.bias_var.get() / 100.0
        self.config.strength = max(0.0, self.strength_var.get() / 100.0)
        self.config.manual_pan = self.manual_var.get() / 100.0
        selected_label = self.curve_var.get()
        self.config.curve = next((key for key, label in AudioPanController.CURVE_LABELS.items() if label == selected_label), "equal_power")
        self._sync_enabled_state()
        self.on_change()

    def _toggle_session_mute(self, session_id: str, var: tk.BooleanVar) -> None:
        """セッション単位のミュート状態を切り替える。"""
        self.controller.set_session_mute(session_id, var.get())

    def render_snapshot(self, snapshot: ProcessSnapshot) -> None:
        """現在のセッション状態をラベル表示へ反映する。"""
        if snapshot.session_count:
            self.status_var.set(f"セッション数: {snapshot.session_count} | PID数: {snapshot.pid_count} | ウィンドウ: {snapshot.window_summary}")
        else:
            self.status_var.set("有効な音声セッションなし")
        self.pan_var.set(f"パン: {snapshot.current_pan:+.2f}")
        if snapshot.window_rect is not None:
            left, top, right, bottom = snapshot.window_rect
            self.position_var.set(f"位置: ({left}, {top}) - ({right}, {bottom})")
        else:
            self.position_var.set("位置: ウィンドウなし")

        active_ids = {session.session_id for session in snapshot.sessions}
        for session_id in list(self.session_widgets.keys()):
            if session_id not in active_ids:
                frame, _var = self.session_widgets.pop(session_id)
                frame.destroy()

        for index, session in enumerate(snapshot.sessions):
            widgets = self.session_widgets.get(session.session_id)
            if widgets is None:
                frame = ttk.Frame(self.sessions_frame)
                frame.grid(row=index, column=0, sticky="ew", pady=(2, 0))
                mute_var = tk.BooleanVar(value=session.muted)
                ttk.Checkbutton(frame, text="ミュート", variable=mute_var, command=lambda sid=session.session_id, var=mute_var: self._toggle_session_mute(sid, var)).grid(row=0, column=0, sticky="w")
                widgets = (frame, mute_var)
                self.session_widgets[session.session_id] = widgets
            frame, mute_var = widgets
            frame.grid(row=index, column=0, sticky="ew", pady=(2, 0))
            mute_var.set(session.muted)


class DesktopMap:
    """仮想デスクトップ上のアプリ位置を簡易表示するキャンバス。"""

    WIDTH = 820
    HEIGHT = 180

    def __init__(self, parent: ttk.Frame) -> None:
        """表示用キャンバスと説明ラベルを作成する。"""
        self.frame = ttk.LabelFrame(parent, text="ウィンドウ位置マップ", padding=12, style="Card.TLabelframe")
        self.frame.columnconfigure(0, weight=1)
        self.caption_var = tk.StringVar(value="画面全体の横方向に対して、音が出ているアプリの位置を表示します。")
        ttk.Label(self.frame, textvariable=self.caption_var, style="Muted.TLabel", justify="left", wraplength=self.WIDTH).grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.canvas = tk.Canvas(self.frame, width=self.WIDTH, height=self.HEIGHT, background=FLUENT_MAP_BG, highlightthickness=1, highlightbackground=FLUENT_BORDER, bd=0)
        self.canvas.grid(row=1, column=0, sticky="ew")

    def grid(self, **kwargs) -> None:
        """親レイアウトへマップを配置する。"""
        self.frame.grid(**kwargs)

    def render(self, snapshots: dict[str, ProcessSnapshot], virtual_bounds: tuple[int, int, int, int]) -> None:
        """取得したウィンドウ位置を仮想デスクトップ上へ描画する。"""
        self.canvas.delete("all")
        left, top, right, bottom = virtual_bounds
        width = max(1, right - left)
        height = max(1, bottom - top)
        scale = min((self.WIDTH - 20) / width, (self.HEIGHT - 30) / height)
        desktop_width = width * scale
        desktop_height = height * scale
        offset_x = (self.WIDTH - desktop_width) / 2
        offset_y = (self.HEIGHT - desktop_height) / 2

        self.canvas.create_rectangle(offset_x, offset_y, offset_x + desktop_width, offset_y + desktop_height, outline="#b8c5d6", width=2, fill=FLUENT_MAP_DESKTOP)
        center_x = offset_x + (((0 - left) / width) * desktop_width)
        self.canvas.create_line(center_x, offset_y, center_x, offset_y + desktop_height, fill="#c2cad6", dash=(4, 4))

        visible = 0
        for process_name, snapshot in snapshots.items():
            if snapshot.session_count <= 0 or snapshot.window_rect is None:
                continue
            visible += 1
            win_left, win_top, win_right, win_bottom = snapshot.window_rect
            rect_left = offset_x + ((win_left - left) * scale)
            rect_top = offset_y + ((win_top - top) * scale)
            rect_right = offset_x + ((win_right - left) * scale)
            rect_bottom = offset_y + ((win_bottom - top) * scale)
            color = FLUENT_AUTO if snapshot.auto_pan else FLUENT_MANUAL
            self.canvas.create_rectangle(rect_left, rect_top, rect_right, rect_bottom, fill=color, outline=color, stipple="gray25")
            self.canvas.create_text(min(rect_right + 8, self.WIDTH - 120), max(rect_top + 8, 16), text=f"{process_name} {snapshot.current_pan:+.2f}", anchor="w", fill=FLUENT_TEXT, font=("Segoe UI", 9))

        self.caption_var.set(f"仮想デスクトップ: 左上 ({left}, {top}) / 右下 ({right}, {bottom}) | 表示中アプリ {visible} 件")


class WindowSoundApp:
    """Tkinter ベースのアプリ本体。"""

    def __init__(self, root: tk.Tk) -> None:
        """ルートウィンドウを受け取り、画面と制御ロジックを初期化する。"""
        self.root = root
        self.store = ConfigStore(CONFIG_PATH)
        self.controller = AudioPanController(self.store)
        self.rows: dict[str, AppRow] = {}

        self.root.title("ウィンドウ音像コントローラ")
        self.root.geometry("900x720")
        self.root.minsize(760, 520)

        self._build_ui()
        self.controller.refresh_sessions()
        self.tick()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self) -> None:
        """ツールバーとスクロール可能なアプリ一覧 UI を構築する。"""
        outer = ttk.Frame(self.root, padding=20, style="TFrame")
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(4, weight=1)

        ttk.Label(outer, style="Header.TLabel", text="ウィンドウ音像コントローラ").grid(row=0, column=0, sticky="w")
        ttk.Label(
            outer,
            text="音が出ているアプリごとに、ウィンドウ位置に合わせて左右の音量バランスを調整します。自動追従が有効な場合は、複数モニタを含む画面全体の横位置に応じて音の方向が変わります。",
            style="Lead.TLabel",
            wraplength=820,
            justify="left",
        ).grid(row=1, column=0, sticky="ew", pady=(6, 0))

        toolbar = ttk.Frame(outer, style="Toolbar.TFrame")
        toolbar.grid(row=2, column=0, sticky="ew", pady=(18, 12))
        toolbar.columnconfigure(4, weight=1)
        ttk.Button(toolbar, text="セッション再読込", command=self.force_refresh, style="Secondary.TButton").grid(row=0, column=0, padx=(0, 8))
        ttk.Button(toolbar, text="設定を保存", command=self.save_settings, style="Accent.TButton").grid(row=0, column=1, padx=(0, 8))
        self.restore_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(toolbar, text="終了時に元のバランスへ戻す", variable=self.restore_var, command=self._update_restore_flag).grid(row=0, column=2, padx=(0, 8))
        self.status_var = tk.StringVar(value="起動中")
        ttk.Label(toolbar, textvariable=self.status_var, style="Lead.TLabel").grid(row=0, column=4, sticky="e")

        self.desktop_map = DesktopMap(outer)
        self.desktop_map.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        canvas = tk.Canvas(outer, highlightthickness=0, background=FLUENT_BG, bd=0)
        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        self.scroll_frame = ttk.Frame(canvas, style="TFrame")
        self.scroll_frame.columnconfigure(0, weight=1)
        self.scroll_frame.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas_window = canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.grid(row=4, column=0, sticky="nsew")
        scrollbar.grid(row=4, column=1, sticky="ns")
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(canvas_window, width=event.width))

    def _update_restore_flag(self) -> None:
        """終了時に元の音量へ戻すかどうかを制御層へ伝える。"""
        self.controller.restore_on_exit = self.restore_var.get()

    def save_settings(self) -> None:
        """現在の GUI 設定を保存する。"""
        self.store.save()
        self.status_var.set(f"保存完了 {time.strftime('%H:%M:%S')}")

    def force_refresh(self) -> None:
        """音声セッション一覧を即時再読み込みする。"""
        self.controller.refresh_sessions()
        self.controller.update()
        self.sync_rows()
        self.status_var.set(f"再読込完了 {time.strftime('%H:%M:%S')}")

    def sync_rows(self) -> None:
        """取得済みスナップショットに合わせて GUI 行を同期する。"""
        process_names = sorted(self.controller.snapshots.keys())
        for process_name in list(self.rows.keys()):
            if process_name not in process_names:
                self.rows[process_name].destroy()
                del self.rows[process_name]

        for index, process_name in enumerate(process_names):
            config = self.store.get(process_name)
            row = self.rows.get(process_name)
            if row is None:
                row = AppRow(self.scroll_frame, process_name, config, self.controller, self.save_settings)
                self.rows[process_name] = row
            row.grid(row=index, column=0, sticky="ew", pady=(0, 10))
            row.render_snapshot(self.controller.snapshots.get(process_name, ProcessSnapshot(process_name=process_name)))

    def tick(self) -> None:
        """定期更新ループでパン制御と画面表示を更新する。"""
        self.controller.update()
        self.sync_rows()
        self.desktop_map.render(self.controller.snapshots, self.controller.virtual_bounds)
        active = sum(1 for snapshot in self.controller.snapshots.values() if snapshot.session_count)
        self.status_var.set(f"表示中アプリ: {active}/{len(self.controller.snapshots)}")
        self.root.after(REFRESH_UI_MS, self.tick)

    def on_close(self) -> None:
        """終了前に設定保存と必要なら音量復元を行う。"""
        self.save_settings()
        self.controller.restore_on_exit = self.restore_var.get()
        self.controller.restore_all_sessions()
        self.root.destroy()
