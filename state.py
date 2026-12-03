from __future__ import annotations

import time
import threading
from dataclasses import dataclass, asdict, replace, field
from typing import Any, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from matrix.tetris import TetrisGame


@dataclass
class ModeSnapshot:
    ok: bool
    display_text: str
    raw: Optional[Any]
    error: Optional[str]
    fetched_at_unix: float


@dataclass
class State:
    time_text: str
    current_mode: str
    current_mode_duration_s: int
    weather: ModeSnapshot
    bus: ModeSnapshot
    excuse: ModeSnapshot
    message: ModeSnapshot
    power_on: bool
    rotation_paused: bool
    forced_mode: str  # "" means no forced mode
    last_error: str
    quiet_hours_active: bool
    engine_demo: bool
    engine_demo_idx: int
    bread_alert: bool
    bread_alert_changed_at: float
    snake_alert: bool
    snake_alert_changed_at: float
    # Tetris — live game object; not serialised to JSON
    tetris_game: Optional[Any] = None  # Optional[TetrisGame]
    time_reminder: bool = False
    time_reminder_changed_at: float = 0.0
    bus_takeover: bool = False
    scheduled_time_reminder: bool = False


def snap_ok(display_text: str, raw: Any) -> ModeSnapshot:
    return ModeSnapshot(
        ok=True,
        display_text=display_text,
        raw=raw,
        error=None,
        fetched_at_unix=time.time(),
    )


def snap_err(msg: str) -> ModeSnapshot:
    return ModeSnapshot(
        ok=False,
        display_text=msg,
        raw=None,
        error=msg,
        fetched_at_unix=time.time(),
    )


class StateStore:
    def __init__(self, initial_time_text: str) -> None:
        now = time.time()
        empty = ModeSnapshot(False, "", None, "not fetched yet", now)
        self._lock = threading.Lock()
        self._state = State(
            time_text=initial_time_text,
            current_mode="weather",
            current_mode_duration_s=10,
            weather=empty,
            bus=empty,
            excuse=empty,
            message=empty,
            power_on=True,
            rotation_paused=False,
            forced_mode="",
            last_error="",
            quiet_hours_active=False,
            engine_demo=False,
            engine_demo_idx=0,
            bread_alert=False,
            bread_alert_changed_at=0.0,
            snake_alert=False,
            snake_alert_changed_at=0.0,
            tetris_game=None,
            time_reminder=False,
            time_reminder_changed_at=0.0,
        )

    def get(self) -> State:
        with self._lock:
            return replace(self._state)

    def update(self, **kwargs) -> None:
        with self._lock:
            unknown = kwargs.keys() - self._state.__dataclass_fields__.keys()
            if unknown:
                raise AttributeError(f"Unknown state fields: {', '.join(sorted(unknown))}")
            for k, v in kwargs.items():
                setattr(self._state, k, v)

    def as_dict(self, st: State | None = None) -> dict:
        # Replace tetris_game with None before serialising — it's a live
        # object with a threading.Lock that can't be deep-copied or JSON'd.
        st = st or self.get()
        safe = replace(st, tetris_game=None)
        return asdict(safe)
