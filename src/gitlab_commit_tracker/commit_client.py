"""GitLab commit fetching client using REST API."""

import asyncio
import logging
from datetime import date
from typing import Any

import httpx
from dateutil.parser import parse as parse_date

from .constants import (
    DEFAULT_GITLAB_API_URL,
    HTTP_FORBIDDEN,
    HTTP_TIMEOUT_SECONDS,
    HTTP_TOO_MANY_REQUESTS,
    HTTP_UNAUTHORIZED,
)
from .exceptions import GitLabAPIError
from .models import Commit


class GitLabCommitClient:
    """Client for fetching commits from GitLab REST API."""

    def __init__(
        self,
        token: str,
        base_url: str = DEFAULT_GITLAB_API_URL,
        verbose: bool = False,
    ):
        self.token = token
        self.base_url = base_url.rstrip("/")
        self.logger = logging.getLogger(__name__)
        self.verbose = verbose

        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    async def _make_request(
        self, endpoint: str, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        """Make paginated REST API request and return all results."""
        all_results = []
        page = 1
        per_page = 100

        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
            while True:
                request_params = {"page": page, "per_page": per_page}
                if params:
                    request_params.update(params)

                try:
                    response = await client.get(
                        f"{self.base_url}{endpoint}",
                        headers=self.headers,
                        params=request_params,
                    )

                    if response.status_code == HTTP_UNAUTHORIZED:
                        raise GitLabAPIError("Unauthorized - check your token")
                    elif response.status_code == HTTP_FORBIDDEN:
                        raise GitLabAPIError("Forbidden - insufficient permissions")
                    elif response.status_code == HTTP_TOO_MANY_REQUESTS:
                        raise GitLabAPIError("Rate limited - too many requests")

                    response.raise_for_status()
                    results = response.json()

                    if not results:  # No more results
                        break

                    all_results.extend(results)

                    # Check if we got less than requested, meaning we're at the end
                    if len(results) < per_page:
                        break

                    page += 1

                except httpx.RequestError as e:
                    raise GitLabAPIError(f"Request failed: {e}") from e

        return all_results

    async def _get_accessible_projects(
        self, groups_config: list[dict[str, Any]] | None = None
    ) -> list[dict[str, Any]]:
        """Get all projects the user has access to, optionally filtered by groups."""
        if groups_config:
            # Fetch projects from specific groups with per-group exclusions
            all_projects = []
            total_excluded = 0

            for group_config in groups_config:
                group_name = group_config["name"]
                excluded_paths = group_config.get("excluded_paths", [])

                if self.verbose:
                    self.logger.info(f"Fetching projects from group: {group_name}")

                group_projects = await self._make_request(
                    f"/groups/{group_name}/projects", {"simple": True, "include_subgroups": True}
                )

                # Filter out excluded paths for this group
                if excluded_paths:
                    original_count = len(group_projects)
                    group_projects = [
                        project
                        for project in group_projects
                        if not any(
                            excluded_path in project.get("path_with_namespace", "")
                            for excluded_path in excluded_paths
                        )
                    ]
                    group_excluded = original_count - len(group_projects)
                    total_excluded += group_excluded

                    if self.verbose and group_excluded > 0:
                        self.logger.info(
                            f"Group '{group_name}' excluded {group_excluded} projects "
                            f"matching: {excluded_paths}"
                        )

                all_projects.extend(group_projects)

                if self.verbose:
                    self.logger.info(
                        f"Found {len(group_projects)} active projects in group '{group_name}'"
                    )

            if self.verbose:
                group_names = [g["name"] for g in groups_config]
                self.logger.info(
                    f"Found {len(all_projects)} total projects across {len(group_names)} groups"
                )
                if total_excluded > 0:
                    self.logger.info(f"Filtered out {total_excluded} excluded projects")

            return all_projects
        else:
            # Original behavior - get all accessible projects
            if self.verbose:
                self.logger.info("Fetching all accessible projects...")

            projects = await self._make_request("/projects", {"membership": True, "simple": True})

            if self.verbose:
                self.logger.info(f"Found {len(projects)} accessible projects")

            return projects

    async def _get_commits_for_project(
        self, project_id: int, project_name: str, username: str, start_date: date, end_date: date
    ) -> list[Commit]:
        """Get commits for a specific project and user."""
        commits = []

        # Convert dates to ISO format
        since_iso = start_date.isoformat() + "T00:00:00Z"
        until_iso = end_date.isoformat() + "T23:59:59Z"

        params = {
            "author": username,
            "since": since_iso,
            "until": until_iso,
            "all": True,  # Get commits from all branches
        }

        try:
            commit_data = await self._make_request(
                f"/projects/{project_id}/repository/commits", params
            )

            for commit in commit_data:
                try:
                    authored_date = parse_date(commit["authored_date"])

                    # Extract branch from web_url or use default
                    # For now, we'll extract what we can from the commit data
                    # Branch information is not directly available in the commit endpoint
                    branch_name = "main"  # Default branch name

                    commits.append(
                        Commit(
                            author_username=username,
                            project_name=project_name,
                            branch_name=branch_name,
                            commit_sha=commit["id"],
                            commit_message=commit["message"],
                            committed_at=authored_date,
                        )
                    )

                except (KeyError, ValueError) as e:
                    self.logger.warning(
                        f"Failed to parse commit {commit.get('id', 'unknown')}: {e}"
                    )
                    continue

        except GitLabAPIError as e:
            self.logger.warning(
                f"Failed to fetch commits for project {project_name} ({project_id}): {e}"
            )

        return commits

    async def _get_user_display_name(self, username: str) -> str:
        """Get user's display name from GitLab API for commit author matching.

        Args:
            username: GitLab username to resolve

        Returns:
            User's display name if found, otherwise falls back to username

        Note:
            The GitLab REST API commits endpoint matches against Git commit author names,
            not GitLab usernames. This method resolves the mapping.
        """
        try:
            users_data = await self._make_request("/users", {"username": username})
            if users_data and len(users_data) > 0:
                user = users_data[0]
                display_name = user.get("name", "").strip()

                # Handle edge case: empty display name
                if not display_name:
                    self.logger.warning(f"User '{username}' has empty display name, using username")
                    display_name = username

                if self.verbose:
                    self.logger.info(
                        f"Resolved username '{username}' to display name '{display_name}'"
                    )
                return display_name
            else:
                self.logger.warning(
                    f"User '{username}' not found in GitLab, using username as fallback"
                )
                return username

        except (httpx.RequestError, GitLabAPIError) as e:
            self.logger.warning(
                f"API error getting display name for '{username}', using username: {e}"
            )
            return username
        except Exception as e:
            self.logger.error(f"Unexpected error resolving display name for '{username}': {e}")
            # For unexpected errors, still return username to avoid breaking the process
            return username

    async def get_commits(
        self,
        usernames: list[str],
        start_date: date,
        end_date: date,
        groups_config: list[dict[str, Any]] | None = None,
    ) -> list[Commit]:
        """Get all commits for the specified users within the date range."""
        all_commits = []

        # Get projects (all accessible or from specific groups)
        projects = await self._get_accessible_projects(groups_config)

        # For each user, check commits in all projects
        # TODO: Consider performance optimization - currently makes N API calls for user resolution.
        # Could batch user lookups if GitLab API supports it, or implement caching for repeated
        # runs.
        for username in usernames:
            user_commits = []

            if self.verbose:
                self.logger.info(f"Fetching commits for user: {username}")

            # Get the user's display name for commit author matching
            display_name = await self._get_user_display_name(username)

            # Check each project for commits by this user
            for project in projects:
                project_id = project["id"]
                project_name = project["name"]

                project_commits = await self._get_commits_for_project(
                    project_id, project_name, display_name, start_date, end_date
                )
                # Set the original username in the commit objects
                for commit in project_commits:
                    commit.author_username = username
                user_commits.extend(project_commits)

            all_commits.extend(user_commits)

            if self.verbose:
                self.logger.info(f"Fetched {len(user_commits)} commits for {username}")

        return all_commits

    def get_commits_sync(
        self,
        usernames: list[str],
        start_date: date,
        end_date: date,
        groups_config: list[dict[str, Any]] | None = None,
    ) -> list[Commit]:
        """Synchronous wrapper for get_commits."""
        return asyncio.run(self.get_commits(usernames, start_date, end_date, groups_config))
