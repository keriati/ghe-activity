"""The Git history of this repository: placeholder commits and generated files."""

from __future__ import annotations

import datetime as dt
import re
from collections import Counter
from collections.abc import Iterator, Mapping
from pathlib import Path

from . import git
from .errors import ActivityError

BOT_NAME = "activity bot"
BOT_EMAIL = "bot@noreply.invalid"
SUBJECT = re.compile(r"activity: (\d{4}-\d{2}-\d{2})")


class History:
    """A checked-out Git repository."""

    def __init__(self, root: Path) -> None:
        """Use the repository at the given path."""
        self.root = root

    def require_clean(self, *paths: str) -> None:
        """Fail if generated files have edits that a sync would commit as its own."""
        if git.run(self.root, "status", "--porcelain", "--", *paths):
            raise ActivityError(f"commit your changes to {' and '.join(paths)} first")

    def activity_days(self) -> Counter[dt.date]:
        """Count the placeholder commits per day."""
        if git.run(self.root, "rev-parse", "--is-shallow-repository").strip() == b"true":
            raise ActivityError("this clone is shallow, so commits would be added twice; run git fetch --unshallow")
        subjects = git.run(self.root, "log", "--format=%s").decode().splitlines()
        return Counter(dt.date.fromisoformat(match[1]) for subject in subjects if (match := SUBJECT.fullmatch(subject)))

    def add_activity(self, days: Mapping[dt.date, int], name: str, email: str, timezone: dt.tzinfo) -> None:
        """Append empty commits to the current branch, all dated noon."""
        branch = git.run(self.root, "symbolic-ref", "HEAD").decode().strip()
        parent = f"from {git.run(self.root, 'rev-parse', 'HEAD').decode().strip()}\n"
        stream = []
        for day, count in sorted(days.items()):
            noon = dt.datetime.combine(day, dt.time(12), timezone)
            person = f"{name} <{email}> {int(noon.timestamp())} {noon:%z}"
            message = f"activity: {day}\n"
            header = f"commit {branch}\nauthor {person}\ncommitter {person}\ndata {len(message)}\n{message}"
            for _ in range(count):
                stream.append(f"{header}{parent}\n")
                parent = ""  # Later commits follow the one before them.
        git.run(self.root, "fast-import", "--quiet", stdin="".join(stream).encode())

    def commit_files(self, files: Mapping[str, str]) -> bool:
        """Write the generated files, commit them as the bot and return whether they changed."""
        for path, text in files.items():
            (self.root / path).write_text(text, encoding="utf-8")
        git.run(self.root, "add", "--", *files)
        if not git.run(self.root, "status", "--porcelain", "--", *files):
            return False
        identity = ("-c", f"user.name={BOT_NAME}", "-c", f"user.email={BOT_EMAIL}")
        message = ("--message", "chore: update statistics")
        git.run(self.root, *identity, "commit", "--quiet", *message, "--", *files)
        return True

    def objects(self) -> Iterator[tuple[str, str, str]]:
        """Yield (type, path, text) for every commit and every file version."""
        listing = git.run(self.root, "rev-list", "--objects", "--all").decode().splitlines()
        paths = {sha: path for sha, _, path in (line.partition(" ") for line in listing)}
        output = git.run(self.root, "cat-file", "--batch", stdin="".join(f"{sha}\n" for sha in paths).encode())
        position = 0
        while position < len(output):
            header_end = output.index(b"\n", position)
            sha, kind, size = output[position:header_end].decode().split()
            body_end = header_end + 1 + int(size)
            # Trees are binary; the names in them are the paths already listed.
            text = "" if kind == "tree" else output[header_end + 1 : body_end].decode(errors="replace")
            yield kind, paths[sha], text
            position = body_end + 1
