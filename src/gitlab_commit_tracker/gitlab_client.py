"""GitLab GraphQL API client."""

import asyncio
import json
import logging
from datetime import date
from typing import Any, Dict, List, Optional

import httpx
from dateutil.parser import parse as parse_date

from .exceptions import GitLabAPIError
from .models import MergeRequest


class GitLabClient:
    """Client for interacting with GitLab's GraphQL API."""

    def __init__(
        self,
        token: str,
        base_url: str = "https://gitlab.com/api/graphql",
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
        self, query: str, variables: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Execute a GraphQL query against GitLab API."""
        payload: Dict[str, Any] = {"query": query}
        if variables:
            payload["variables"] = variables

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    self.base_url,
                    headers=self.headers,
                    json=payload
                )
                response.raise_for_status()

                data: Dict[str, Any] = response.json()

                if "errors" in data:
                    error_msg = "; ".join([
                        error.get("message", "Unknown error")
                        for error in data["errors"]
                    ])
                    raise GitLabAPIError(f"GraphQL errors: {error_msg}")

                return data

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 401:
                    raise GitLabAPIError(
                        "Authentication failed. Please check your GitLab token."
                    )
                elif e.response.status_code == 403:
                    raise GitLabAPIError(
                        "Access forbidden. Please check your token permissions."
                    )
                elif e.response.status_code == 429:
                    raise GitLabAPIError("Rate limit exceeded. Please try again later.")
                else:
                    raise GitLabAPIError(
                        f"HTTP {e.response.status_code}: {e.response.text}"
                    )
            except httpx.RequestError as e:
                raise GitLabAPIError(f"Network error: {e}")

    def discover_users(self) -> List[str]:
        """Discover all accessible users."""
        # This is a simplified implementation - in practice, you might need
        # to query specific groups or projects to find relevant users
        query = """
        query {
            users(first: 100) {
                nodes {
                    username
                }
                pageInfo {
                    hasNextPage
                    endCursor
                }
            }
        }
        """

        users = []
        try:
            result = asyncio.run(self._execute_query(query))
            if "data" in result and "users" in result["data"]:
                for user in result["data"]["users"]["nodes"]:
                    users.append(user["username"])
        except Exception as e:
            self.logger.warning(f"Could not discover users: {e}")

        return users

    async def _get_user_merge_requests(
        self,
        usernames: List[str],
        start_date: date,
        end_date: date,
        after_cursor: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get merge requests for specified users within date range."""

        # Format dates for GraphQL (ISO format)
        start_iso = start_date.isoformat()
        end_iso = end_date.isoformat()

        # Build usernames list for GraphQL
        usernames_str = json.dumps(usernames)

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
                        first: 100{after_clause}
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

    async def get_merge_requests(
        self,
        usernames: List[str],
        start_date: date,
        end_date: date
    ) -> List[MergeRequest]:
        """Get all merge requests for users within the specified date range."""

        all_merge_requests = []

        # Process users in batches to avoid API limits
        batch_size = 10  # Adjust based on API limits

        for i in range(0, len(usernames), batch_size):
            batch_usernames = usernames[i:i + batch_size]

            if self.verbose:
                self.logger.info(
                    f"Processing batch {i//batch_size + 1}: "
                    f"{len(batch_usernames)} users"
                )

            after_cursor = None

            while True:
                try:
                    result = await self._get_user_merge_requests(
                        batch_usernames, start_date, end_date, after_cursor
                    )

                    if "data" not in result or "users" not in result["data"]:
                        break

                    users_data = result["data"]["users"]["nodes"]

                    for user_data in users_data:
                        username = user_data["username"]
                        mrs_data = user_data["authoredMergeRequests"]

                        for mr in mrs_data["nodes"]:
                            try:
                                merged_at = parse_date(mr["mergedAt"])

                                merge_request = MergeRequest(
                                    author_username=username,
                                    project_name=mr["project"]["name"],
                                    target_branch=mr["targetBranch"],
                                    merged_at=merged_at
                                )

                                all_merge_requests.append(merge_request)

                            except (ValueError, KeyError) as e:
                                self.logger.warning(
                                    f"Skipping invalid merge request data: {e}"
                                )

                        # Check if we need to paginate
                        page_info = mrs_data.get("pageInfo", {})
                        if page_info.get("hasNextPage"):
                            after_cursor = page_info.get("endCursor")
                        else:
                            after_cursor = None
                            break

                    if not after_cursor:
                        break

                except GitLabAPIError:
                    raise
                except Exception as e:
                    self.logger.error(f"Error processing batch: {e}")
                    break

            # Small delay between batches to be respectful of API limits
            await asyncio.sleep(0.1)

        if self.verbose:
            self.logger.info(
                f"Retrieved {len(all_merge_requests)} total merge requests"
            )

        return all_merge_requests

    def get_merge_requests_sync(
        self,
        usernames: List[str],
        start_date: date,
        end_date: date
    ) -> List[MergeRequest]:
        """Synchronous wrapper for get_merge_requests."""
        return asyncio.run(self.get_merge_requests(usernames, start_date, end_date))

