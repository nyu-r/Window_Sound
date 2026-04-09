"""Application entrypoint helpers."""

from __future__ import annotations

import tkinter as tk

from .theme import apply_fluent_theme
from .ui import WindowSoundApp


def main() -> None:
    """アプリを起動して Tk のイベントループを開始する。"""
    root = tk.Tk()
    apply_fluent_theme(root)
    app = WindowSoundApp(root)
    app._update_restore_flag()
    root.mainloop()
