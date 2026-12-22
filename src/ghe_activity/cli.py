"""Command line: read, count, render, check, commit."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from pathlib import Path

from . import privacy, readme, server, source, stats
from .config import Config
from .errors import ActivityError
from .history import History
from .models import PullRequests

README = "README.md"
STATS = "stats.json"


def _arguments(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="ghe_activity", description="Sync my activity on a private server.")
    parser.add_argument("--root", type=Path, default=Path(), help="the checked-out repository")
    parser.add_argument("--dry-run", action="store_true", help="only show what would change")
    parser.add_argument("--offline", action="store_true", help="use the source clone and the saved totals as they are")
    return parser.parse_args(argv)


def _saved_pull_requests(root: Path) -> PullRequests | None:
    path = root / STATS
    return PullRequests(**json.loads(path.read_text(encoding="utf-8"))) if path.exists() else None


def _pull_requests(root: Path, config: Config, *, offline: bool) -> PullRequests | None:
    """Return fresh totals, or the saved ones if the server does not answer."""
    if not offline:
        try:
            return server.read_pull_requests(config)
        except ActivityError as error:
            print(f"warning: {error}; keeping the saved ones", file=sys.stderr)
    return _saved_pull_requests(root)


def _report(counted: Mapping[dt.date, int], existing: Mapping[dt.date, int], missing: Mapping[dt.date, int]) -> None:
    for day, count in missing.items():
        print(f"{day}{count:>5}")
    totals = (sum(days.values()) for days in (counted, existing, missing))
    print("{} commits counted, {} already here, {} to add".format(*totals))
    if surplus := sum(count > counted.get(day, 0) for day, count in existing.items()):
        print(f"{surplus} days have more activity commits than counted; they stay as they are")


def sync(options: argparse.Namespace, config: Config, today: dt.date) -> None:
    """Bring the repository up to date with everything before today."""
    history = History(options.root)
    history.require_clean(README, STATS)
    if not options.offline:
        source.fetch(config)
    commits = source.read_commits(config, today)
    if not commits:
        raise ActivityError("no own commits found; check author_emails")

    numbers = stats.commit_stats(commits)
    existing = history.activity_days()
    missing = stats.missing_days(numbers.days, existing)
    _report(numbers.days, existing, missing)

    pull_requests = _pull_requests(options.root, config, offline=options.offline)
    text = (options.root / README).read_text(encoding="utf-8")
    files = {README: readme.render(text, numbers, pull_requests)}
    if pull_requests:
        files[STATS] = json.dumps(asdict(pull_requests), indent=2) + "\n"

    terms = privacy.private_terms(config)
    generated = (("generated", path, content) for path, content in files.items())
    if leaks := privacy.find_leaks([*history.objects(), *generated], terms):
        raise ActivityError("private names found, nothing was added:\n  " + "\n  ".join(leaks))
    print(f"privacy check passed for {len(terms)} names")

    if options.dry_run:
        print(files[README])
        return
    history.add_activity(missing, config.commit_name, config.commit_email, config.timezone)
    changed = history.commit_files(files)
    print("ready to push" if missing or changed else "nothing to do")


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command and return its exit status."""
    options = _arguments(argv)
    try:
        config = Config.load(options.root / "config.json")
        sync(options, config, dt.datetime.now(config.timezone).date())
    except ActivityError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0
