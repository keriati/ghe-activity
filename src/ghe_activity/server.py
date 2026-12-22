"""Ask the GitHub Enterprise server for what a clone does not contain."""

from __future__ import annotations

import json
import subprocess

from .config import Config
from .errors import ActivityError
from .models import PullRequests

TIMEOUT_SECONDS = 30
QUERY = """
query($opened: String!, $reviewed: String!) {
  opened: search(query: $opened, type: ISSUE) { issueCount }
  reviewed: search(query: $reviewed, type: ISSUE) { issueCount }
}
"""


def read_pull_requests(config: Config) -> PullRequests:
    """Read both totals with a single small request, so a huge repository costs nothing extra."""
    scope = f"repo:{config.github_repository} is:pr"
    login = config.github_login
    variables = {
        "query": QUERY,
        "opened": f"{scope} author:{login}",
        "reviewed": f"{scope} reviewed-by:{login} -author:{login}",
    }
    fields = [part for name, value in variables.items() for part in ("--raw-field", f"{name}={value}")]
    command = ["gh", "api", "graphql", "--hostname", config.github_host, *fields]
    try:
        output = subprocess.run(command, check=True, capture_output=True, timeout=TIMEOUT_SECONDS).stdout
        data = json.loads(output)["data"]
        return PullRequests(data["opened"]["issueCount"], data["reviewed"]["issueCount"])
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as error:
        raise ActivityError(f"cannot read the pull request totals ({type(error).__name__})") from None
