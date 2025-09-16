"""GitLab user discovery from projects and groups."""

import asyncio
import logging
from typing import Any

import httpx

from .constants import (
    API_RATE_LIMIT_DELAY,
    DEFAULT_GITLAB_URL,
    GROUP_PAGE_SIZE,
    HTTP_FORBIDDEN,
    HTTP_TIMEOUT_SECONDS,
    HTTP_TOO_MANY_REQUESTS,
    HTTP_UNAUTHORIZED,
    MAX_GROUPS_TO_ANALYZE,
    MAX_PROJECTS_TO_ANALYZE,
    PROJECT_PAGE_SIZE,
)
from .exceptions import GitLabAPIError


class GitLabUserDiscovery:
    """Client for discovering users from GitLab projects and groups."""

    def __init__(
        self,
        token: str,
        base_url: str = DEFAULT_GITLAB_URL,
        verbose: bool = False,
    ):
        self.token = token
        self.base_url = base_url
        self.logger = logging.getLogger(__name__)
        self.verbose = verbose

        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    async def _execute_query(
        self, query: str, variables: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Execute a GraphQL query against GitLab API."""
        payload: dict[str, Any] = {"query": query}
        if variables:
            payload["variables"] = variables

        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
            try:
                response = await client.post(self.base_url, headers=self.headers, json=payload)
                response.raise_for_status()

                data: dict[str, Any] = response.json()

                if "errors" in data:
                    error_msg = "; ".join(
                        [error.get("message", "Unknown error") for error in data["errors"]]
                    )
                    raise GitLabAPIError(f"GraphQL errors: {error_msg}")

                return data

            except httpx.HTTPStatusError as e:
                if e.response.status_code == HTTP_UNAUTHORIZED:
                    raise GitLabAPIError("Authentication failed. Please check your GitLab token.")
                elif e.response.status_code == HTTP_FORBIDDEN:
                    raise GitLabAPIError("Access forbidden. Please check your token permissions.")
                elif e.response.status_code == HTTP_TOO_MANY_REQUESTS:
                    raise GitLabAPIError("Rate limit exceeded. Please try again later.")
                else:
                    raise GitLabAPIError(f"HTTP {e.response.status_code}: {e.response.text}")
            except httpx.RequestError as e:
                raise GitLabAPIError(f"Network error: {e}")

    def discover_users(self) -> list[str]:
        """Discover users from accessible projects and groups."""
        users: set[str] = set()

        # Strategy 1: Get users from accessible projects
        project_users = asyncio.run(self._discover_users_from_projects())
        users.update(project_users)

        # Strategy 2: Get users from accessible groups
        group_users = asyncio.run(self._discover_users_from_groups())
        users.update(group_users)

        if self.verbose:
            self.logger.info(f"Discovered {len(users)} unique users from projects and groups")

        return sorted(list(users))

    async def _discover_users_from_projects(self) -> list[str]:
        """Discover users from accessible projects."""
        users: set[str] = set()

        projects_query = f"""
        query {{
            projects(membership: true, first: {PROJECT_PAGE_SIZE}) {{
                nodes {{
                    id
                    name
                    fullPath
                }}
                pageInfo {{
                    hasNextPage
                    endCursor
                }}
            }}
        }}
        """

        try:
            result = await self._execute_query(projects_query)
            if "data" not in result or "projects" not in result["data"]:
                return list(users)

            projects = result["data"]["projects"]["nodes"]

            if self.verbose:
                self.logger.info(f"Found {len(projects)} accessible projects")

            # Get project members for each project
            for project in projects[:MAX_PROJECTS_TO_ANALYZE]:
                members_query = f"""
                query {{
                    project(fullPath: "{project["fullPath"]}") {{
                        projectMembers {{
                            nodes {{
                                user {{
                                    username
                                }}
                            }}
                        }}
                    }}
                }}
                """

                try:
                    member_result = await self._execute_query(members_query)
                    if (
                        "data" in member_result
                        and "project" in member_result["data"]
                        and member_result["data"]["project"]
                        and "projectMembers" in member_result["data"]["project"]
                    ):
                        members = member_result["data"]["project"]["projectMembers"]["nodes"]
                        for member in members:
                            if member.get("user") and member["user"].get("username"):
                                users.add(member["user"]["username"])

                    await asyncio.sleep(API_RATE_LIMIT_DELAY)

                except Exception as e:
                    if self.verbose:
                        self.logger.warning(
                            f"Could not get members for project {project['name']}: {e}"
                        )
                    continue

        except Exception as e:
            self.logger.warning(f"Could not discover users from projects: {e}")

        return list(users)

    async def _discover_users_from_groups(self) -> list[str]:
        """Discover users from accessible groups."""
        users: set[str] = set()

        groups_query = f"""
        query {{
            groups(first: {GROUP_PAGE_SIZE}) {{
                nodes {{
                    id
                    name
                    fullPath
                }}
            }}
        }}
        """

        try:
            result = await self._execute_query(groups_query)
            if "data" not in result or "groups" not in result["data"]:
                return list(users)

            groups = result["data"]["groups"]["nodes"]

            if self.verbose:
                self.logger.info(f"Found {len(groups)} accessible groups")

            # Get group members for each group
            for group in groups[:MAX_GROUPS_TO_ANALYZE]:
                members_query = f"""
                query {{
                    group(fullPath: "{group["fullPath"]}") {{
                        groupMembers {{
                            nodes {{
                                user {{
                                    username
                                }}
                            }}
                        }}
                    }}
                }}
                """

                try:
                    member_result = await self._execute_query(members_query)
                    if (
                        "data" in member_result
                        and "group" in member_result["data"]
                        and member_result["data"]["group"]
                        and "groupMembers" in member_result["data"]["group"]
                    ):
                        members = member_result["data"]["group"]["groupMembers"]["nodes"]
                        for member in members:
                            if member.get("user") and member["user"].get("username"):
                                users.add(member["user"]["username"])

                    await asyncio.sleep(API_RATE_LIMIT_DELAY)

                except Exception as e:
                    if self.verbose:
                        self.logger.warning(f"Could not get members for group {group['name']}: {e}")
                    continue

        except Exception as e:
            self.logger.warning(f"Could not discover users from groups: {e}")

        return list(users)
