"""Make sure nothing private ends up in this public repository."""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable

from .config import Config


def private_terms(config: Config) -> set[str]:
    """Return what must not appear: addresses, the server, the repository and the listed terms."""
    repository = config.github_repository.lower()
    return {
        *config.author_emails,
        *config.private_terms,
        *repository.split("/"),
        repository,
        config.github_host.lower(),
        str(config.source).lower(),
    }


def find_leaks(objects: Iterable[tuple[str, str, str]], terms: Collection[str]) -> list[str]:
    """Return where a term occurs as a whole word, without repeating the term."""
    words = "|".join(re.escape(term) for term in sorted(terms))
    pattern = re.compile(rf"(?<![\w-])(?:{words})(?![\w-])", re.IGNORECASE)
    return [
        f"{kind} {'(name hidden)' if pattern.search(path) else path}".rstrip()
        for kind, path, text in objects
        if pattern.search(path) or pattern.search(text)
    ]
