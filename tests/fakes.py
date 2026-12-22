"""Test doubles and builders."""

import subprocess
from pathlib import Path
from typing import Any

SETTINGS: dict[str, Any] = {
    "source": "/work/clone",
    "remote": "origin",
    "branch": "main",
    "author_emails": ["me@work.test", "Laptop@home.test"],
    "commit_name": "Me",
    "commit_email": "me@public.test",
    "timezone": "Europe/Berlin",
    "github_host": "git.work.test",
    "github_repository": "Team/secret-app",
    "github_login": "me",
    "private_terms": ["Acme"],
}


def git(root: Path, *args: str) -> str:
    command = ["git", "-C", str(root), *args]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout.removesuffix("\n")


def init(path: Path) -> Path:
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    git(path, "config", "user.name", "Test")
    git(path, "config", "user.email", "test@public.test")
    return path


class Upstream:
    """The private repository on the server, where work gets committed."""

    def __init__(self, path: Path) -> None:
        self.path = init(path)

    def commit(
        self, date: str, message: str = "fix: x", *, email: str = "me@work.test", files: dict[str, str] | None = None
    ) -> None:
        for name, text in (files or {}).items():
            (self.path / name).write_text(text, encoding="utf-8")
        git(self.path, "add", ".")
        author = ("--author", f"Someone <{email}>", "--date", date)
        git(self.path, "commit", "--quiet", "--allow-empty", *author, "--message", message)


def install_gh(folder: Path, script: str) -> None:
    """Put a fake `gh` into a folder."""
    folder.mkdir(exist_ok=True)
    path = folder / "gh"
    path.write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
    path.chmod(0o700)
