"""Read my commits from the local clone of the private repository."""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Iterator
from itertools import chain
from pathlib import PurePosixPath

from . import git
from .config import Config
from .models import Commit

FIELDS = ("%H", "%at", "%ae", "%B")


def fetch(config: Config) -> None:
    """Update the remote-tracking branch; local branches and files stay untouched."""
    git.run(config.source, "fetch", "--quiet", config.remote, config.branch)


def read_commits(config: Config, today: dt.date) -> list[Commit]:
    """Return the commits I wrote or co-wrote on finished days, without merges."""
    emails = sorted(config.author_emails)
    addresses = "|".join(re.escape(email) for email in emails)
    co_author = re.compile(rf"^co-authored-by:.*<(?:{addresses})>", re.IGNORECASE | re.MULTILINE)
    # Git narrows a long history down quickly; the exact check follows below.
    written = _log(config, *(f"--author=<{email}>" for email in emails))
    shared = _log(config, *(f"--grep=<{email}>" for email in emails))
    commits = {}
    for sha, timestamp, email, message, changes in chain(written, shared):
        day = dt.datetime.fromtimestamp(int(timestamp), config.timezone).date()
        if day < today and (email.lower() in config.author_emails or co_author.search(message)):
            commits[sha] = _parse(day, message, changes)
    return list(commits.values())


def _log(config: Config, *filters: str) -> Iterator[tuple[str, ...]]:
    """Yield the fields and the changed files of every matching commit."""
    output = git.run(
        config.source,
        "log",
        "--no-merges",
        "--no-renames",
        "--numstat",
        f"--format=%x00{'%x00'.join(FIELDS)}%x00",
        "--fixed-strings",
        "--regexp-ignore-case",
        *filters,
        config.tracking_branch,
    )
    values = output.decode(errors="replace").split("\0")[1:]
    width = len(FIELDS) + 1
    return zip(*(values[start::width] for start in range(width)), strict=True)


def _parse(day: dt.date, message: str, changes: str) -> Commit:
    added = deleted = 0
    suffixes = set()
    for line in filter(None, changes.split("\n")):
        plus, minus, path = line.split("\t")
        if plus != "-":  # Git counts no lines in binary files.
            added += int(plus)
            deleted += int(minus)
        suffixes.add(PurePosixPath(path.strip('"')).suffix.lower())
    return Commit(day, message.partition("\n")[0], added, deleted, frozenset(suffixes))
