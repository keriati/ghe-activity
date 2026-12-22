import datetime as dt

from ghe_activity import stats
from ghe_activity.models import Commit

DAY = dt.date(2026, 1, 1)
NEXT = DAY + dt.timedelta(1)


def test_streaks() -> None:
    assert stats.day_streak([]) == 0
    assert stats.day_streak([DAY]) == 1
    assert stats.day_streak([DAY + dt.timedelta(3), NEXT, DAY, DAY]) == 2


def test_summarizes_commits() -> None:
    result = stats.commit_stats(
        [
            Commit(NEXT, 'Revert "feat: a"'),
            Commit(DAY, "feat(ui)!: a", 5, 1, frozenset({".ts", ".tsx", ".lock"})),
            Commit(DAY, "fix: b", 1, 9, frozenset({".ts", ".py"})),
            Commit(DAY, "docs(manual): c"),
            Commit(DAY, "docsify: d", 1, 1, frozenset({".css"})),
        ]
    )
    assert list(result.days.items()) == [(DAY, 4), (NEXT, 1)]
    assert result.languages == ("TypeScript", "CSS", "Python")
    assert (result.docs, result.shrinking, result.reverts, result.streak, result.total) == (1, 1, 1, 2, 5)


def test_missing_days_are_never_negative() -> None:
    later = DAY + dt.timedelta(2)
    assert stats.missing_days({DAY: 3, NEXT: 1, later: 2}, {DAY: 1, NEXT: 5}) == {DAY: 2, later: 2}
