"""GitLab GraphQL API client facade."""

from datetime import date
from typing import Any

from .commit_client import GitLabCommitClient
from .constants import DEFAULT_GITLAB_URL
from .merge_request_client import GitLabMergeRequestClient
from .models import Commit, MergeRequest
from .user_discovery import GitLabUserDiscovery


class GitLabClient:
    """Facade client for GitLab operations.

    Combines user discovery, merge request and commit fetching.
    """

    def __init__(
        self,
        token: str,
        base_url: str = DEFAULT_GITLAB_URL,
        verbose: bool = False,
    ):
        self.user_discovery = GitLabUserDiscovery(token, base_url, verbose)
        self.merge_request_client = GitLabMergeRequestClient(token, base_url, verbose)
        # Use REST API URL for commit client
        rest_base_url = base_url.replace("/api/graphql", "").rstrip("/")
        self.commit_client = GitLabCommitClient(token, f"{rest_base_url}/api/v4", verbose)

    def discover_users(self) -> list[str]:
        """Discover users from accessible projects and groups."""
        return self.user_discovery.discover_users()

    def get_merge_requests_sync(
        self, usernames: list[str], start_date: date, end_date: date
    ) -> list[MergeRequest]:
        """Synchronous wrapper for get_merge_requests."""
        return self.merge_request_client.get_merge_requests_sync(usernames, start_date, end_date)

    def get_commits_sync(
        self,
        usernames: list[str],
        start_date: date,
        end_date: date,
        groups_config: list[dict[str, Any]] | None = None,
    ) -> list[Commit]:
        """Synchronous wrapper for get_commits."""
        return self.commit_client.get_commits_sync(usernames, start_date, end_date, groups_config)
