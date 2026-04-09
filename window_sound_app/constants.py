"""Shared constants for the Window Sound app."""

from pathlib import Path


CONFIG_PATH = Path(__file__).resolve().parent.parent / "app_settings.json"
REFRESH_AUDIO_SECONDS = 1.0
REFRESH_UI_MS = 250
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79

FLUENT_BG = "#f3f3f3"
FLUENT_SURFACE = "#ffffff"
FLUENT_SURFACE_ALT = "#f8f8f8"
FLUENT_BORDER = "#d9d9d9"
FLUENT_TEXT = "#1f1f1f"
FLUENT_MUTED = "#5e5e5e"
FLUENT_ACCENT = "#0f6cbd"
FLUENT_ACCENT_HOVER = "#115ea3"
FLUENT_TRACK = "#d0d7de"
FLUENT_MAP_BG = "#f7f9fc"
FLUENT_MAP_DESKTOP = "#edf2f8"
FLUENT_AUTO = "#0f6cbd"
FLUENT_MANUAL = "#d97706"

CURVE_LABELS = {
    "equal_power": "自然",
    "linear": "直線",
    "smoothstep": "なめらか",
}
