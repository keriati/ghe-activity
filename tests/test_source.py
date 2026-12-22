import datetime as dt

from ghe_activity import source
from ghe_activity.config import Config
from ghe_activity.models import Commit

from .fakes import Upstream, git

TODAY = dt.date(2026, 1, 8)
DAY = dt.date(2026, 1, 6)


def read(config: Config) -> list[Commit]:
    source.fetch(config)
    return source.read_commits(config, TODAY)


def test_reads_the_facts_of_a_commit(upstream: Upstream, config: Config) -> None:
    upstream.commit("2026-01-05T10:00:00Z", files={"a.ts": "1\n2\n3\n", "old.PY": "1\n", "ü.css": "1\n"})
    (upstream.path / "old.PY").unlink()
    (upstream.path / "logo.png").write_bytes(b"\0\1")
    upstream.commit("2026-01-06T10:00:00Z", "feat: title\n\nbody", files={"a.ts": "1\n4\n"})
    newest, _ = read(config)
    assert newest == Commit(DAY, "feat: title", 1, 3, frozenset({".ts", ".py", ".png"}))


def test_counts_only_my_addresses(upstream: Upstream, config: Config) -> None:
    for email in ("ME@Work.test", "laptop@home.test", "notme@work.test", "me@work.test.example"):
        upstream.commit("2026-01-06T10:00:00Z", email, email=email)
    assert {commit.subject for commit in read(config)} == {"ME@Work.test", "laptop@home.test"}


def test_counts_co_authored_commits_once(upstream: Upstream, config: Config) -> None:
    trailer = "Co-authored-by: Me <Me@work.test>"
    upstream.commit("2026-01-06T10:00:00Z", f"shared\n\n{trailer}", email="other@work.test")
    upstream.commit("2026-01-06T10:00:00Z", f"mine\n\n{trailer}")
    upstream.commit("2026-01-06T10:00:00Z", "mention\n\nAsk <me@work.test>", email="other@work.test")
    assert sorted(commit.subject for commit in read(config)) == ["mine", "shared"]


def test_uses_the_local_day_and_skips_today(upstream: Upstream, config: Config) -> None:
    upstream.commit("2026-01-05T23:30:00Z", "after midnight")
    upstream.commit("2026-01-07T23:30:00Z", "already today")
    assert [(commit.day, commit.subject) for commit in read(config)] == [(DAY, "after midnight")]


def test_skips_merges(upstream: Upstream, config: Config) -> None:
    git(upstream.path, "switch", "--quiet", "--create", "topic")
    upstream.commit("2026-01-06T10:00:00Z", "work")
    git(upstream.path, "switch", "--quiet", "main")
    git(upstream.path, "-c", "user.email=me@work.test", "merge", "--quiet", "--no-ff", "topic", "--message", "merge")
    assert [commit.subject for commit in read(config)] == ["work"]


def test_fetching_leaves_the_checkout_alone(upstream: Upstream, config: Config) -> None:
    before = git(config.source, "rev-parse", "HEAD")
    upstream.commit("2026-01-06T10:00:00Z")
    assert len(read(config)) == 1
    assert git(config.source, "rev-parse", "HEAD") == before
