import datetime as dt
from dataclasses import replace

import pytest

from ghe_activity import readme
from ghe_activity.errors import ActivityError
from ghe_activity.models import CommitStats, PullRequests

LANGUAGES = ("TypeScript", "CSS", "Python", "Shell")
DAYS = {dt.date(2025, 5, 1): 700, dt.date(2026, 1, 6): 600, dt.date(2026, 1, 7): 700}
COMMITS = CommitStats(DAYS, LANGUAGES, docs=5, shrinking=2, reverts=1, streak=2)
PULL_REQUESTS = PullRequests(opened=1, reviewed=1400)
TEMPLATE = "before\n<!-- stats:start -->\nold\n<!-- stats:end -->\nafter\n"


def test_writes_the_statistics_as_text() -> None:
    assert readme.section(COMMITS, PULL_REQUESTS).splitlines() == [
        "So far: **2,000 commits on 3 days** since 2025. Mostly TypeScript, CSS and Python.",
        "",
        "- 🚀 1 pull request opened.",
        "- 👀 1,400 pull requests of other people reviewed.",
        "- 📅 Busiest year: 2026, with 1,300 commits.",
        "- 🔥 Busiest day: 7 January 2026, with 700 commits.",
        "- 🏃 Longest streak: 2 days in a row. Weekends exist for a reason.",
        "- 🧹 2 commits deleted more than they added. The best kind.",
        "- 📚 5 commits just for documentation.",
        "- ↩️ 1 revert. Careful or stubborn, you decide.",
        "",
        "_Up to 7 January 2026_",
    ]


def test_leaves_out_what_has_no_data() -> None:
    text = readme.section(replace(COMMITS, languages=()), None)
    assert "Mostly" not in text
    assert "pull request" not in text


@pytest.mark.parametrize(("count", "expected"), [(1, "Mostly TypeScript."), (2, "Mostly TypeScript and CSS.")])
def test_names_fewer_languages(count: int, expected: str) -> None:
    assert expected in readme.section(replace(COMMITS, languages=LANGUAGES[:count]), None)


def test_replaces_only_the_statistics() -> None:
    text = readme.render(TEMPLATE, COMMITS, PULL_REQUESTS)
    assert text.startswith("before\n<!-- stats:start -->\nSo far")
    assert text.endswith("2026_\n<!-- stats:end -->\nafter\n")
    assert "old" not in text
    assert readme.render(text, COMMITS, PULL_REQUESTS) == text


def test_needs_markers() -> None:
    with pytest.raises(ActivityError, match="markers"):
        readme.render("nothing here", COMMITS, None)
