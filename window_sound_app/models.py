"""Data models used across the Window Sound app."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AppConfig:
    """Per-app pan settings editable from the GUI."""

    auto_pan: bool = True
    bias: float = 0.0
    strength: float = 1.0
    manual_pan: float = 0.0
    curve: str = "equal_power"


@dataclass
class WindowInfo:
    """A visible top-level window candidate."""

    hwnd: int
    pid: int
    title: str
    class_name: str
    rect: tuple[int, int, int, int]
    center_x: float
    is_foreground: bool
    z_order: int


@dataclass
class SessionBinding:
    """Runtime binding from a Windows audio session to control interfaces."""

    instance_id: str
    process_name: str
    pid: int
    session: object
    simple_volume: object
    channel_volume: object
    channel_count: int
    base_levels: list[float]
    last_applied: tuple[float, ...] | None = None


@dataclass
class SessionSnapshot:
    """UI-friendly view of an active audio session."""

    session_id: str
    pid: int
    title: str
    pan: float
    muted: bool
    window_rect: tuple[int, int, int, int] | None = None


@dataclass
class ProcessSnapshot:
    """Aggregated UI state for one process name."""

    process_name: str
    pid_count: int = 0
    session_count: int = 0
    current_pan: float = 0.0
    window_summary: str = "ウィンドウなし"
    session_pans: dict[int, float] = field(default_factory=dict)
    window_rect: tuple[int, int, int, int] | None = None
    auto_pan: bool = True
    sessions: list[SessionSnapshot] = field(default_factory=list)
