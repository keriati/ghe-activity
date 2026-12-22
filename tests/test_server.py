from pathlib import Path

import pytest

from ghe_activity import server
from ghe_activity.config import Config
from ghe_activity.errors import ActivityError
from ghe_activity.models import PullRequests

from .fakes import SETTINGS, install_gh

CONFIG = Config.from_json(SETTINGS)


def test_reads_both_totals_with_one_request(gh: Path) -> None:
    assert server.read_pull_requests(CONFIG) == PullRequests(opened=3, reviewed=1400)
    arguments = (gh / "log").read_text(encoding="utf-8").splitlines()
    assert arguments.count("graphql") == 1
    assert "--paginate" not in arguments
    assert "git.work.test" in arguments
    assert "opened=repo:Team/secret-app is:pr author:me" in arguments
    assert "reviewed=repo:Team/secret-app is:pr reviewed-by:me -author:me" in arguments


@pytest.mark.parametrize("script", ["exit 1", "echo oops", "echo '{\"data\": null}'", "exec sleep 5"])
def test_reports_a_server_without_an_answer(gh: Path, script: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(server, "TIMEOUT_SECONDS", 0.5)
    install_gh(gh, script)
    with pytest.raises(ActivityError, match="cannot read the pull request totals"):
        server.read_pull_requests(CONFIG)


def test_reports_a_missing_client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(ActivityError, match="FileNotFoundError"):
        server.read_pull_requests(CONFIG)
