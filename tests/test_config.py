import json
from pathlib import Path

import pytest

from ghe_activity.config import Config
from ghe_activity.errors import ActivityError

from .fakes import SETTINGS


def test_reads_settings(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text(json.dumps({**SETTINGS, "source": "~/clone"}), encoding="utf-8")
    config = Config.load(path)
    assert config.source == Path.home() / "clone"
    assert config.author_emails == {"me@work.test", "laptop@home.test"}
    assert config.private_terms == {"acme"}
    assert config.tracking_branch == "refs/remotes/origin/main"


def test_the_example_is_complete() -> None:
    assert Config.load(Path(__file__).parent.parent / "config.example.json")


@pytest.mark.parametrize("name", ["source", "author_emails", "commit_email", "timezone", "github_login"])
def test_names_a_missing_setting(name: str) -> None:
    with pytest.raises(ActivityError, match=f"{name} is not set"):
        Config.from_json({**SETTINGS, name: ""})


def test_rejects_an_unknown_time_zone() -> None:
    with pytest.raises(ActivityError, match="not a known time zone"):
        Config.from_json({**SETTINGS, "timezone": "Moon/Base"})


def test_explains_an_unusable_file(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    with pytest.raises(ActivityError, match=r"config\.example\.json"):
        Config.load(path)
    path.write_text("{", encoding="utf-8")
    with pytest.raises(ActivityError, match="not valid JSON"):
        Config.load(path)
