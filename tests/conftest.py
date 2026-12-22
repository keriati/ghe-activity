import os
from pathlib import Path

import pytest

from ghe_activity.config import Config

from .fakes import SETTINGS, Upstream, git, init, install_gh

GH_ANSWER = '{"data": {"opened": {"issueCount": 3}, "reviewed": {"issueCount": 1400}}}'


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A repository with one real commit and an empty statistics section."""
    path = init(tmp_path / "repository")
    (path / "README.md").write_text("# Hello\n\n<!-- stats:start -->\n<!-- stats:end -->\n", encoding="utf-8")
    git(path, "add", ".")
    git(path, "commit", "--quiet", "--message", "feat: start")
    return path


@pytest.fixture
def upstream(tmp_path: Path) -> Upstream:
    """A private repository with one commit of somebody else."""
    repository = Upstream(tmp_path / "upstream")
    repository.commit("2025-12-31T10:00:00Z", email="other@work.test")
    return repository


@pytest.fixture
def config(upstream: Upstream, tmp_path: Path) -> Config:
    """Settings for a clone of the private repository."""
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "--quiet", str(upstream.path), str(clone))
    return Config.from_json({**SETTINGS, "source": str(clone)})


@pytest.fixture
def gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The folder of a fake `gh` that logs its arguments and knows two totals."""
    folder = tmp_path / "bin"
    install_gh(folder, f"printf '%s\\n' \"$@\" >> '{folder}/log'\necho '{GH_ANSWER}'")
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")
    return folder
