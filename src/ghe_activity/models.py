"""The data passed between the modules."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass


@dataclass(frozen=True)
class Commit:
    """The few facts about a commit that the statistics need."""

    day: dt.date
    subject: str
    added: int = 0
    deleted: int = 0
    suffixes: frozenset[str] = frozenset()


@dataclass(frozen=True)
class PullRequests:
    """Totals that only the server knows."""

    opened: int
    reviewed: int


@dataclass(frozen=True)
class CommitStats:
    """Totals over all counted commits."""

    days: dict[dt.date, int]
    languages: tuple[str, ...]
    docs: int
    shrinking: int
    reverts: int
    streak: int

    @property
    def total(self) -> int:
        """Number of commits."""
        return sum(self.days.values())
