"""Unbiased dice rolls backed by the operating system's random source."""

from __future__ import annotations

import secrets
from typing import Callable


DIE_SIDES = 6
RandBelow = Callable[[int], int]


def roll_die(randbelow: RandBelow | None = None) -> int:
    """Return one uniformly distributed six-sided die result."""
    random_below = secrets.randbelow if randbelow is None else randbelow
    return random_below(DIE_SIDES) + 1


def roll_dice_pair(randbelow: RandBelow | None = None) -> tuple[int, int]:
    """Roll two independent six-sided dice from the same random source."""
    return roll_die(randbelow), roll_die(randbelow)
