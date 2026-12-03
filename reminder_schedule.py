from __future__ import annotations

from datetime import date


class CycleReminder:
    """Count completed rotations while eligible and show a timed reminder."""

    def __init__(self, cycles: int = 1, duration_s: float = 12) -> None:
        self.cycles = max(1, cycles)
        self.duration_s = max(0.0, duration_s)
        self.count = 0
        self.day: date | None = None
        self.active_until = 0.0

    def update(self, *, day: date, eligible: bool, now: float, completed: bool = False) -> bool:
        if self.day != day or not eligible:
            self.day = day
            self.count = 0
            self.active_until = 0.0
        if not eligible:
            return False
        if completed:
            self.count += 1
            if self.count >= self.cycles:
                self.count = 0
                self.active_until = now + self.duration_s
        return now < self.active_until
