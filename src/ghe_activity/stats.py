"""Turn commits into the published numbers."""

from __future__ import annotations

import datetime as dt
import re
from collections import Counter
from collections.abc import Iterable, Mapping
from itertools import pairwise

from .models import Commit, CommitStats

DOCS = re.compile(r"docs(?:\([^)]*\))?!?:", re.IGNORECASE)

_SUFFIXES = {
    "CSS": ".css .less .sass .scss",
    "HTML": ".html",
    "Java": ".java",
    "JavaScript": ".js .mjs .cjs .jsx",
    "Python": ".py",
    "Rust": ".rs",
    "Shell": ".sh .bash .zsh",
    "TypeScript": ".ts .mts .cts .tsx",
}
LANGUAGES = {suffix: language for language, suffixes in _SUFFIXES.items() for suffix in suffixes.split()}


def day_streak(days: Iterable[dt.date]) -> int:
    """Return the most days in a row."""
    ordered = sorted(set(days))
    best = current = min(len(ordered), 1)
    for before, after in pairwise(ordered):
        current = current + 1 if (after - before).days == 1 else 1
        best = max(best, current)
    return best


def commit_stats(commits: Iterable[Commit]) -> CommitStats:
    """Summarize the commits."""
    commits = list(commits)
    days = Counter(commit.day for commit in commits)
    languages: Counter[str] = Counter()
    for commit in commits:
        languages.update({LANGUAGES[suffix] for suffix in commit.suffixes if suffix in LANGUAGES})
    return CommitStats(
        days=dict(sorted(days.items())),
        languages=tuple(sorted(languages, key=lambda name: (-languages[name], name))),
        docs=sum(bool(DOCS.match(commit.subject)) for commit in commits),
        shrinking=sum(commit.deleted > commit.added for commit in commits),
        reverts=sum(commit.subject.lower().startswith("revert") for commit in commits),
        streak=day_streak(days),
    )


def missing_days(counted: Mapping[dt.date, int], existing: Mapping[dt.date, int]) -> dict[dt.date, int]:
    """Return how many activity commits each day still needs."""
    gaps = {day: count - existing.get(day, 0) for day, count in counted.items()}
    return {day: gap for day, gap in gaps.items() if gap > 0}
