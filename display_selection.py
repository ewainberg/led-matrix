from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DisplaySelection:
    kind: str
    reason: str


def select_display(state) -> DisplaySelection:
    """Resolve display priority in one place for both rendering and status."""
    if not state.power_on:
        return DisplaySelection("off", "power is off")
    if state.tetris_game is not None:
        return DisplaySelection("tetris", "game is active")
    if state.bus_takeover:
        return DisplaySelection("bus_takeover", "bus is arriving")
    if state.scheduled_time_reminder:
        return DisplaySelection("time_reminder", "scheduled Thursday reminder")
    if state.snake_alert:
        return DisplaySelection("snake_alert", "manual snake alert")
    if state.bread_alert:
        return DisplaySelection("bread_alert", "manual bread alert")
    if state.time_reminder or state.current_mode == "time_reminder":
        return DisplaySelection("time_reminder", "manual reminder")
    return DisplaySelection("normal", "rotation or forced mode")
