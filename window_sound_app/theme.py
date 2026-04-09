"""Fluent-like ttk theme helpers."""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from .constants import (
    FLUENT_ACCENT,
    FLUENT_ACCENT_HOVER,
    FLUENT_BG,
    FLUENT_BORDER,
    FLUENT_MUTED,
    FLUENT_SURFACE,
    FLUENT_SURFACE_ALT,
    FLUENT_TEXT,
    FLUENT_TRACK,
)


def pick_font_family(root: tk.Tk, *candidates: str) -> str:
    """利用可能なフォント候補から最初に見つかったものを返す。"""
    available = set(tkfont.families(root))
    for family in candidates:
        if family in available:
            return family
    return "TkDefaultFont"


def apply_fluent_theme(root: tk.Tk) -> ttk.Style:
    """Windows Fluent Design 風の配色と余白設定を ttk へ適用する。"""
    root.configure(background=FLUENT_BG)
    style = ttk.Style(root)
    style.theme_use("clam")

    jp_font = pick_font_family(root, "Yu Gothic UI", "Yu Gothic", "Meiryo UI", "Meiryo")
    jp_heading_font = pick_font_family(root, "Yu Gothic UI Semibold", "Yu Gothic UI", "Meiryo UI", "Meiryo")
    en_font = pick_font_family(root, "Segoe UI Variable Text", "Segoe UI", "Arial")
    en_heading_font = pick_font_family(root, "Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI")
    mono_font = pick_font_family(root, "Cascadia Mono", "Consolas")

    root.option_add("*Font", (jp_font, 10))
    root.option_add("*TCombobox*Listbox.font", (jp_font, 10))

    style.configure(".", background=FLUENT_BG, foreground=FLUENT_TEXT)
    style.configure("TFrame", background=FLUENT_BG)
    style.configure("Surface.TFrame", background=FLUENT_SURFACE)
    style.configure("Toolbar.TFrame", background=FLUENT_BG)
    style.configure("Card.TLabelframe", background=FLUENT_SURFACE, borderwidth=1, relief="solid", bordercolor=FLUENT_BORDER, padding=14)
    style.configure("Card.TLabelframe.Label", background=FLUENT_SURFACE, foreground=FLUENT_TEXT, font=(en_heading_font, 11, "bold"))
    style.configure("TLabel", background=FLUENT_BG, foreground=FLUENT_TEXT, font=(jp_font, 10))
    style.configure("Surface.TLabel", background=FLUENT_SURFACE, foreground=FLUENT_TEXT, font=(jp_font, 10))
    style.configure("Muted.TLabel", background=FLUENT_SURFACE, foreground=FLUENT_MUTED, font=(jp_font, 10))
    style.configure("Status.TLabel", background=FLUENT_SURFACE, foreground=FLUENT_MUTED, font=(jp_font, 10))
    style.configure("Header.TLabel", background=FLUENT_BG, foreground=FLUENT_TEXT, font=(jp_heading_font, 18, "bold"))
    style.configure("Lead.TLabel", background=FLUENT_BG, foreground=FLUENT_MUTED, font=(jp_font, 10))
    style.configure("Value.TLabel", background=FLUENT_SURFACE, foreground=FLUENT_TEXT, font=(en_font, 10))
    style.configure("Accent.TButton", font=(jp_font, 10, "bold"), foreground="#ffffff", background=FLUENT_ACCENT, borderwidth=0, focusthickness=0, padding=(14, 8))
    style.map("Accent.TButton", background=[("active", FLUENT_ACCENT_HOVER), ("pressed", FLUENT_ACCENT_HOVER)], foreground=[("disabled", "#d6e8f7")])
    style.configure("Secondary.TButton", background=FLUENT_SURFACE, foreground=FLUENT_TEXT, borderwidth=1, relief="solid", bordercolor=FLUENT_BORDER, font=(jp_font, 10), padding=(14, 8))
    style.map("Secondary.TButton", background=[("active", FLUENT_SURFACE_ALT), ("pressed", FLUENT_SURFACE_ALT)])
    style.configure("TCheckbutton", background=FLUENT_SURFACE, foreground=FLUENT_TEXT, font=(jp_font, 10), indicatorcolor=FLUENT_SURFACE, indicatormargin=6, padding=(0, 2))
    style.map("TCheckbutton", background=[("active", FLUENT_SURFACE)], indicatorcolor=[("selected", FLUENT_ACCENT), ("pressed", FLUENT_ACCENT_HOVER)])
    style.configure("TCombobox", fieldbackground=FLUENT_SURFACE, background=FLUENT_SURFACE, foreground=FLUENT_TEXT, font=(jp_font, 10), bordercolor=FLUENT_BORDER, lightcolor=FLUENT_BORDER, darkcolor=FLUENT_BORDER, arrowcolor=FLUENT_TEXT, padding=6)
    style.map("TCombobox", fieldbackground=[("readonly", FLUENT_SURFACE)])
    style.configure("Horizontal.TScale", background=FLUENT_SURFACE, troughcolor=FLUENT_TRACK, bordercolor=FLUENT_TRACK, lightcolor=FLUENT_TRACK, darkcolor=FLUENT_TRACK)
    style.configure("Vertical.TScrollbar", background=FLUENT_SURFACE_ALT, troughcolor=FLUENT_BG, arrowcolor=FLUENT_MUTED, bordercolor=FLUENT_BG)
    style.configure("TLabelframe", background=FLUENT_SURFACE)
    style.configure("TLabelframe.Label", background=FLUENT_SURFACE, foreground=FLUENT_TEXT)
    style.configure("Mono.TLabel", background=FLUENT_SURFACE, foreground=FLUENT_MUTED, font=(mono_font, 9))
    return style
