"""Settings, read from a file that Git ignores because it names private things."""

from __future__ import annotations

import json
import zoneinfo
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import ActivityError


@dataclass(frozen=True)
class Config:
    """Everything a sync needs to know."""

    source: Path
    remote: str
    branch: str
    author_emails: frozenset[str]
    commit_name: str
    commit_email: str
    timezone: zoneinfo.ZoneInfo
    github_host: str
    github_repository: str
    github_login: str
    private_terms: frozenset[str]

    @property
    def tracking_branch(self) -> str:
        """The full name of the branch to read in the source clone."""
        return f"refs/remotes/{self.remote}/{self.branch}"

    @classmethod
    def load(cls, path: Path) -> Config:
        """Read the settings from a JSON file."""
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise ActivityError(f"{path.name} is missing; copy config.example.json and fill it in") from None
        except ValueError as error:
            raise ActivityError(f"{path.name} is not valid JSON: {error}") from None
        return cls.from_json(data)

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> Config:
        """Check the settings and fail on the first missing one."""

        def required(name: str) -> Any:
            if not data.get(name):
                raise ActivityError(f"{name} is not set")
            return data[name]

        try:
            timezone = zoneinfo.ZoneInfo(required("timezone"))
        except (zoneinfo.ZoneInfoNotFoundError, ValueError):
            raise ActivityError("timezone is not a known time zone") from None

        return cls(
            source=Path(required("source")).expanduser(),
            remote=required("remote"),
            branch=required("branch"),
            author_emails=frozenset(email.lower() for email in required("author_emails")),
            commit_name=required("commit_name"),
            commit_email=required("commit_email"),
            timezone=timezone,
            github_host=required("github_host"),
            github_repository=required("github_repository"),
            github_login=required("github_login"),
            private_terms=frozenset(term.lower() for term in data.get("private_terms", [])),
        )
