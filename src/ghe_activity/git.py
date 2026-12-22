"""Run Git."""

from __future__ import annotations

import subprocess
from pathlib import Path

from .errors import ActivityError


def run(root: Path, *args: str, stdin: bytes | None = None) -> bytes:
    """Run a Git command in a repository and return its output."""
    try:
        return subprocess.run(["git", "-C", root, *args], check=True, capture_output=True, input=stdin).stdout
    except subprocess.CalledProcessError as error:
        detail = error.stderr.decode(errors="replace").strip()
        raise ActivityError(f"git {args[0]} failed: {detail}") from None
