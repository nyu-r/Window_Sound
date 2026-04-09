"""Window enumeration helpers for matching windows to audio sessions."""

from __future__ import annotations

import ctypes

from .constants import SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN, SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN
from .models import WindowInfo


user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi


class WindowTracker:
    """画面上のトップレベルウィンドウ情報を収集する。"""

    IGNORED_CLASSES = {
        "ApplicationFrameInputSinkWindow",
        "Windows.UI.Core.CoreWindow",
        "Progman",
        "Shell_TrayWnd",
    }

    @staticmethod
    def _is_window_cloaked(hwnd: int) -> bool:
        """DWM 上で非表示扱いのウィンドウかどうかを返す。"""
        cloaked = ctypes.c_uint(0)
        try:
            result = dwmapi.DwmGetWindowAttribute(
                ctypes.wintypes.HWND(hwnd),
                14,
                ctypes.byref(cloaked),
                ctypes.sizeof(cloaked),
            )
        except OSError:
            return False
        return result == 0 and bool(cloaked.value)

    @staticmethod
    def _get_title(hwnd: int) -> str:
        """ウィンドウタイトル文字列を取得する。"""
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return ""
        buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buffer, len(buffer))
        return buffer.value.strip()

    @staticmethod
    def _get_rect(hwnd: int) -> tuple[int, int, int, int] | None:
        """ウィンドウ矩形をスクリーン座標で取得する。"""
        rect = ctypes.wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return None
        return rect.left, rect.top, rect.right, rect.bottom

    @staticmethod
    def _get_class_name(hwnd: int) -> str:
        """ウィンドウクラス名を取得する。"""
        buffer = ctypes.create_unicode_buffer(256)
        length = user32.GetClassNameW(hwnd, buffer, len(buffer))
        if length <= 0:
            return ""
        return buffer.value.strip()

    @staticmethod
    def _resolve_root_owner(hwnd: int) -> int:
        """所有関係をたどった代表ウィンドウハンドルを返す。"""
        return int(user32.GetAncestor(hwnd, 3))

    @staticmethod
    def _is_candidate_window(class_name: str, width: int, height: int) -> bool:
        """位置追跡対象にしてよいトップレベルウィンドウか判定する。"""
        if class_name in WindowTracker.IGNORED_CLASSES:
            return False
        if width < 60 or height < 40:
            return False
        return True

    @staticmethod
    def enumerate_windows() -> dict[int, list[WindowInfo]]:
        """PID ごとに候補となるトップレベルウィンドウ一覧を返す。"""
        foreground = user32.GetForegroundWindow()
        windows_by_pid: dict[int, list[WindowInfo]] = {}
        z_order = 0
        callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)

        @callback_type
        def callback(hwnd: int, _lparam: int) -> bool:
            nonlocal z_order
            if not user32.IsWindowVisible(hwnd):
                return True
            if user32.IsIconic(hwnd):
                return True
            if WindowTracker._is_window_cloaked(hwnd):
                return True

            root_hwnd = WindowTracker._resolve_root_owner(hwnd)
            if root_hwnd and root_hwnd != hwnd:
                return True

            title = WindowTracker._get_title(hwnd)
            class_name = WindowTracker._get_class_name(hwnd)
            rect = WindowTracker._get_rect(hwnd)
            if rect is None:
                return True

            left, top, right, bottom = rect
            width = right - left
            height = bottom - top
            if width <= 0 or height <= 0:
                return True
            if not WindowTracker._is_candidate_window(class_name, width, height):
                return True

            pid = ctypes.wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            windows_by_pid.setdefault(pid.value, []).append(
                WindowInfo(
                    hwnd=hwnd,
                    pid=pid.value,
                    title=title,
                    class_name=class_name,
                    rect=rect,
                    center_x=left + (width / 2.0),
                    is_foreground=(hwnd == foreground),
                    z_order=z_order,
                )
            )
            z_order += 1
            return True

        user32.EnumWindows(callback, 0)
        return windows_by_pid

    @staticmethod
    def get_virtual_screen_bounds() -> tuple[int, int, int, int]:
        """複数モニタを含む仮想デスクトップ全体の矩形を返す。"""
        left = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
        top = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
        width = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
        height = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
        return left, top, left + width, top + height
