import datetime as dt
import zoneinfo
from pathlib import Path

import pytest

from ghe_activity.errors import ActivityError
from ghe_activity.history import History

from .fakes import git

BERLIN = zoneinfo.ZoneInfo("Europe/Berlin")
WINTER = dt.date(2026, 1, 2)
SUMMER = dt.date(2026, 7, 1)


def test_adds_empty_commits_at_noon(root: Path) -> None:
    history = History(root)
    history.add_activity({SUMMER: 1, WINTER: 2}, "Me", "me@public.test", BERLIN)
    assert git(root, "log", "-3", "--format=%an %ae %aI %cI").splitlines() == [
        "Me me@public.test 2026-07-01T12:00:00+02:00 2026-07-01T12:00:00+02:00",
        "Me me@public.test 2026-01-02T12:00:00+01:00 2026-01-02T12:00:00+01:00",
        "Me me@public.test 2026-01-02T12:00:00+01:00 2026-01-02T12:00:00+01:00",
    ]
    assert git(root, "diff", "HEAD~3", "HEAD") == ""
    assert git(root, "status", "--porcelain") == ""
    assert history.activity_days() == {WINTER: 2, SUMMER: 1}


def test_refuses_to_count_in_a_shallow_clone(root: Path, tmp_path: Path) -> None:
    git(root, "commit", "--quiet", "--allow-empty", "--message", "activity: 2026-01-02")
    git(tmp_path, "clone", "--quiet", "--depth", "1", root.as_uri(), "shallow")
    with pytest.raises(ActivityError, match="shallow"):
        History(tmp_path / "shallow").activity_days()


def test_commits_only_changed_generated_files(root: Path) -> None:
    (root / "draft.txt").write_text("mine", encoding="utf-8")
    git(root, "add", "draft.txt")
    history = History(root)
    assert [history.commit_files({"new.txt": "text\n"}) for _ in range(2)] == [True, False]
    assert git(root, "log", "--format=%ae").splitlines() == ["bot@noreply.invalid", "test@public.test"]
    assert git(root, "status", "--porcelain") == "A  draft.txt"


def test_notices_edits_to_generated_files(root: Path) -> None:
    history = History(root)
    history.require_clean("README.md")
    (root / "README.md").write_text("edited", encoding="utf-8")
    with pytest.raises(ActivityError, match=r"README\.md"):
        history.require_clean("README.md")


def test_lists_old_versions_and_messages(root: Path) -> None:
    (root / "note.txt").write_text("old words", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "--quiet", "--message", "add a note")
    git(root, "rm", "--quiet", "note.txt")
    git(root, "commit", "--quiet", "--message", "remove it")
    objects = list(History(root).objects())
    assert ("blob", "note.txt", "old words") in objects
    assert any(kind == "commit" and "add a note" in text for kind, _, text in objects)


def test_reports_what_git_said(tmp_path: Path) -> None:
    with pytest.raises(ActivityError, match=r"git rev-parse failed: .*not a git repository"):
        History(tmp_path).activity_days()
