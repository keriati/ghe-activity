"""Write the statistics into the README."""

from __future__ import annotations

import datetime as dt
from collections import Counter
from collections.abc import Mapping
from typing import TypeVar

from .errors import ActivityError
from .models import CommitStats, PullRequests

START = "<!-- stats:start -->"
END = "<!-- stats:end -->"
TOP_LANGUAGES = 3

Key = TypeVar("Key", dt.date, int)


def _count(number: int, noun: str) -> str:
    return f"{number:,} {noun}" if number == 1 else f"{number:,} {noun}s"


def _join(words: tuple[str, ...]) -> str:
    return " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)


def _date(day: dt.date) -> str:
    return f"{day.day} {day:%B %Y}"


def _busiest(counts: Mapping[Key, int]) -> tuple[Key, int]:
    """Return the entry with the highest count, the latest one if several share it."""
    return max(counts.items(), key=lambda item: (item[1], item[0]))


def _summary(commits: CommitStats) -> str:
    text = f"So far: **{_count(commits.total, 'commit')} on {_count(len(commits.days), 'day')}**"
    text += f" since {min(commits.days).year}."
    if commits.languages:
        text += f" Mostly {_join(commits.languages[:TOP_LANGUAGES])}."
    return text


def _pull_request_lines(pull_requests: PullRequests | None) -> list[str]:
    if not pull_requests:
        return []
    return [
        f"🚀 {_count(pull_requests.opened, 'pull request')} opened.",
        f"👀 {_count(pull_requests.reviewed, 'pull request')} of other people reviewed.",
    ]


def _commit_lines(commits: CommitStats) -> list[str]:
    years: Counter[int] = Counter()
    for day, count in commits.days.items():
        years[day.year] += count
    top_year, in_year = _busiest(years)
    top_day, on_day = _busiest(commits.days)
    return [
        f"📅 Busiest year: {top_year}, with {_count(in_year, 'commit')}.",
        f"🔥 Busiest day: {_date(top_day)}, with {_count(on_day, 'commit')}.",
        f"🏃 Longest streak: {_count(commits.streak, 'day')} in a row. Weekends exist for a reason.",
        f"🧹 {_count(commits.shrinking, 'commit')} deleted more than they added. The best kind.",
        f"📚 {_count(commits.docs, 'commit')} just for documentation.",
        f"↩️ {_count(commits.reverts, 'revert')}. Careful or stubborn, you decide.",
    ]


def section(commits: CommitStats, pull_requests: PullRequests | None) -> str:
    """Return the statistics as Markdown, which only changes when the numbers do."""
    lines = [*_pull_request_lines(pull_requests), *_commit_lines(commits)]
    return "\n".join(
        [_summary(commits), "", *(f"- {line}" for line in lines), "", f"_Up to {_date(max(commits.days))}_"]
    )


def render(readme: str, commits: CommitStats, pull_requests: PullRequests | None) -> str:
    """Return the README with fresh statistics."""
    before, start, rest = readme.partition(START)
    _, end, after = rest.partition(END)
    if not (start and end):
        raise ActivityError("README.md has no statistics markers")
    return f"{before}{START}\n{section(commits, pull_requests)}\n{END}{after}"
