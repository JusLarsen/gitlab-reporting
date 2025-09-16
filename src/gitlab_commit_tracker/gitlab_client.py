"""GitLab GraphQL API client facade."""

from datetime import date

from .constants import DEFAULT_GITLAB_URL
from .merge_request_client import GitLabMergeRequestClient
from .models import MergeRequest
from .user_discovery import GitLabUserDiscovery


class GitLabClient:
    """Facade client for GitLab operations combining user discovery and merge request fetching."""

    def __init__(
        self,
        token: str,
        base_url: str = DEFAULT_GITLAB_URL,
        verbose: bool = False,
    ):
        self.user_discovery = GitLabUserDiscovery(token, base_url, verbose)
        self.merge_request_client = GitLabMergeRequestClient(token, base_url, verbose)

    def discover_users(self) -> list[str]:
        """Discover users from accessible projects and groups."""
        return self.user_discovery.discover_users()

    def get_merge_requests_sync(
        self, usernames: list[str], start_date: date, end_date: date
    ) -> list[MergeRequest]:
        """Synchronous wrapper for get_merge_requests."""
        return self.merge_request_client.get_merge_requests_sync(usernames, start_date, end_date)
