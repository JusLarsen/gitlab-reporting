"""GitLab merge request fetching client."""

import asyncio
import json
import logging
from datetime import date
from typing import Any

import httpx
from dateutil.parser import parse as parse_date

from .constants import (
    DEFAULT_GITLAB_URL,
    GRAPHQL_PAGE_SIZE,
    HTTP_FORBIDDEN,
    HTTP_TIMEOUT_SECONDS,
    HTTP_TOO_MANY_REQUESTS,
    HTTP_UNAUTHORIZED,
)
from .exceptions import GitLabAPIError
from .models import MergeRequest


class GitLabMergeRequestClient:
    """Client for fetching merge requests from GitLab GraphQL API."""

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

    async def get_merge_requests(
        self, usernames: list[str], start_date: date, end_date: date
    ) -> list[MergeRequest]:
        """Get all merge requests for users within the specified date range."""

        all_merge_requests = []

        # Process each user individually to handle proper pagination
        for username in usernames:
            if self.verbose:
                self.logger.info(f"Processing user: {username}")

            user_merge_requests = await self._get_user_merge_requests(
                username, start_date, end_date
            )
            all_merge_requests.extend(user_merge_requests)

            # Small delay between users to be respectful of API limits
            await asyncio.sleep(0.1)

        if self.verbose:
            self.logger.info(f"Retrieved {len(all_merge_requests)} total merge requests")

        return all_merge_requests

    async def _get_user_merge_requests(
        self, username: str, start_date: date, end_date: date
    ) -> list[MergeRequest]:
        """Get all merge requests for a single user with proper pagination."""

        user_merge_requests = []
        after_cursor = None

        while True:
            try:
                result = await self._fetch_user_merge_requests_page(
                    username, start_date, end_date, after_cursor
                )

                if "data" not in result or "users" not in result["data"]:
                    break

                users_data = result["data"]["users"]["nodes"]
                if not users_data:
                    break

                user_data = users_data[0]  # Only one user in this query
                mrs_data = user_data["authoredMergeRequests"]

                for mr in mrs_data["nodes"]:
                    try:
                        merged_at = parse_date(mr["mergedAt"])

                        merge_request = MergeRequest(
                            author_username=username,
                            project_name=mr["project"]["name"],
                            target_branch=mr["targetBranch"],
                            merged_at=merged_at,
                        )

                        user_merge_requests.append(merge_request)

                    except (ValueError, KeyError) as e:
                        self.logger.warning(f"Skipping invalid merge request data: {e}")

                # Check if we need to paginate
                page_info = mrs_data.get("pageInfo", {})
                if page_info.get("hasNextPage") and page_info.get("endCursor"):
                    after_cursor = page_info.get("endCursor")
                else:
                    break

            except GitLabAPIError:
                raise
            except Exception as e:
                self.logger.error(f"Error processing user {username}: {e}")
                break

        if self.verbose and user_merge_requests:
            self.logger.info(f"Found {len(user_merge_requests)} MRs for {username}")

        return user_merge_requests

    async def _fetch_user_merge_requests_page(
        self, username: str, start_date: date, end_date: date, after_cursor: str | None = None
    ) -> dict[str, Any]:
        """Fetch a single page of merge requests for a user."""
        # Format dates for GraphQL (ISO format)
        start_iso = start_date.isoformat()
        end_iso = end_date.isoformat()

        # Build usernames list for GraphQL
        usernames_str = json.dumps([username])

        after_clause = f', after: "{after_cursor}"' if after_cursor else ""

        query = f"""
        query {{
            users(usernames: {usernames_str}) {{
                nodes {{
                    username
                    authoredMergeRequests(
                        mergedAfter: "{start_iso}",
                        mergedBefore: "{end_iso}",
                        state: merged,
                        first: {GRAPHQL_PAGE_SIZE}{after_clause}
                    ) {{
                        nodes {{
                            targetBranch
                            mergedAt
                            project {{
                                name
                            }}
                        }}
                        pageInfo {{
                            hasNextPage
                            endCursor
                        }}
                    }}
                }}
            }}
        }}
        """

        return await self._execute_query(query)

    def get_merge_requests_sync(
        self, usernames: list[str], start_date: date, end_date: date
    ) -> list[MergeRequest]:
        """Synchronous wrapper for get_merge_requests."""
        return asyncio.run(self.get_merge_requests(usernames, start_date, end_date))
