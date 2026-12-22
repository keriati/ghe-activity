import json
from pathlib import Path

import pytest

from ghe_activity import cli
from ghe_activity.config import Config

from .fakes import SETTINGS, Upstream, git, install_gh


@pytest.fixture
def work(root: Path, config: Config, upstream: Upstream, gh: Path) -> Upstream:
    """Settings for a server with three commits of mine; tests may add more."""
    (root / "config.json").write_text(json.dumps({**SETTINGS, "source": str(config.source)}), encoding="utf-8")
    (root / ".gitignore").write_text("/config.json\n", encoding="utf-8")
    git(root, "add", ".gitignore")
    git(root, "commit", "--quiet", "--message", "chore: ignore the settings")
    assert gh.exists()
    for date in ("2026-01-01T10:00:00Z", "2026-01-01T11:00:00Z", "2026-01-02T10:00:00Z"):
        upstream.commit(date)
    return upstream


def run(root: Path, *options: str) -> int:
    return cli.main(["--root", str(root), *options])


def activity(root: Path) -> int:
    return git(root, "log", "--format=%s").count("activity: ")


def test_syncs_only_what_is_new(root: Path, work: Upstream, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(root) == 0
    assert activity(root) == 3
    text = (root / "README.md").read_text(encoding="utf-8")
    assert "**3 commits on 2 days** since 2026" in text
    assert "1,400 pull requests of other people reviewed" in text
    assert git(root, "status", "--porcelain") == ""
    assert capsys.readouterr().out.endswith("ready to push\n")

    head = git(root, "rev-parse", "HEAD")
    assert run(root) == 0
    assert git(root, "rev-parse", "HEAD") == head
    assert capsys.readouterr().out.endswith("nothing to do\n")

    work.commit("2026-01-01T12:00:00Z")
    assert run(root) == 0
    assert activity(root) == 4


@pytest.mark.usefixtures("work")
def test_a_dry_run_changes_nothing(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    head = git(root, "rev-parse", "HEAD")
    assert run(root, "--dry-run") == 0
    assert "**3 commits on 2 days**" in capsys.readouterr().out
    assert git(root, "rev-parse", "HEAD") == head
    assert git(root, "status", "--porcelain") == ""


@pytest.mark.usefixtures("work")
def test_keeps_the_totals_of_a_silent_server(root: Path, gh: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(root) == 0
    text = (root / "README.md").read_text(encoding="utf-8")
    install_gh(gh, "exit 1")
    assert run(root) == 0
    assert "keeping the saved ones" in capsys.readouterr().err
    assert (root / "README.md").read_text(encoding="utf-8") == text


def test_offline_contacts_nobody(root: Path, work: Upstream, gh: Path) -> None:
    assert run(root) == 0
    (gh / "log").unlink()
    work.commit("2026-01-03T10:00:00Z")
    assert run(root, "--offline") == 0
    assert activity(root) == 3
    assert not (gh / "log").exists()


@pytest.mark.usefixtures("work")
def test_keeps_surplus_commits(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(root) == 0
    git(root, "commit", "--quiet", "--allow-empty", "--message", "activity: 2026-01-01")
    assert run(root, "--offline") == 0
    assert activity(root) == 4
    assert "1 days have more" in capsys.readouterr().out


@pytest.mark.usefixtures("work")
def test_a_leak_stops_everything(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    git(root, "commit", "--quiet", "--allow-empty", "--message", "docs: mention ACME")
    assert run(root) == 1
    assert "nothing was added" in capsys.readouterr().err
    assert activity(root) == 0


@pytest.mark.usefixtures("work")
def test_stops_without_commits(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    settings = json.loads((root / "config.json").read_text(encoding="utf-8"))
    (root / "config.json").write_text(json.dumps({**settings, "author_emails": ["no@work.test"]}), encoding="utf-8")
    assert run(root) == 1
    assert "author_emails" in capsys.readouterr().err
