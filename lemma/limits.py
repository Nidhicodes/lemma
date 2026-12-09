"""Validator-side limits on how much checking any one hotkey can cost.

Registration burn makes each hotkey cost TAO. On top of that, a hotkey gets a fixed
check-time budget per window, and a submission that times out puts the hotkey on
cooldown, so a miner cannot make validators burn CPU for free.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CheckBudget:
    seconds_per_window: float = 120.0
    timeout_cooldown_windows: int = 3
    _spent: dict[str, float] = field(default_factory=dict)
    _cooldown_until: dict[str, int] = field(default_factory=dict)
    _window: int = -1

    def start_window(self, window: int) -> None:
        if window != self._window:
            self._window = window
            self._spent.clear()

    def allowed(self, hotkey: str, timeout_s: float) -> tuple[bool, str]:
        until = self._cooldown_until.get(hotkey, -1)
        if self._window < until:
            return False, f"cooldown until window {until} after a checker timeout"
        if self._spent.get(hotkey, 0.0) + timeout_s > self.seconds_per_window:
            return False, "check-time budget for this window used up"
        return True, ""

    def record(self, hotkey: str, seconds: float, timed_out: bool) -> None:
        self._spent[hotkey] = self._spent.get(hotkey, 0.0) + seconds
        if timed_out:
            self._cooldown_until[hotkey] = self._window + 1 + self.timeout_cooldown_windows
