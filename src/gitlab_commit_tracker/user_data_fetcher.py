"""REST API client for fetching user-level data from GitLab."""

import json
import logging
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()
load_dotenv(".env.local")


class UserDataFetcher:
    """Fetch user-level data using GitLab REST API."""

    def __init__(
        self, token: str, base_url: str = "https://gitlab.com/api/v4", verbose: bool = False
    ):
        self.token = token
        self.base_url = base_url.rstrip("/")
        self.verbose = verbose
        self.logger = logging.getLogger(__name__)

        self.client = httpx.Client(headers={"Authorization": f"Bearer {token}"}, timeout=30.0)

    def get_user_details(self, username: str) -> dict[str, Any] | None:
        """Get detailed user information via REST API."""
        try:
            response = self.client.get(f"{self.base_url}/users", params={"username": username})
            response.raise_for_status()

            users = response.json()
            if users:
                user = users[0]
                return {
                    "id": user.get("id"),
                    "username": user.get("username"),
                    "name": user.get("name"),
                    "email": user.get("email"),
                    "state": user.get("state"),
                    "created_at": user.get("created_at"),
                    "last_activity_on": user.get("last_activity_on"),
                    "web_url": user.get("web_url"),
                }
            return None

        except httpx.RequestError as e:
            self.logger.error(f"Failed to fetch user {username}: {e}")
            return None
        except httpx.HTTPStatusError as e:
            self.logger.error(f"HTTP error for user {username}: {e.response.status_code}")
            return None

    def get_user_activity(self, user_id: int, from_date: str | None = None) -> list[dict[str, Any]]:
        """Get user activity events via REST API."""
        try:
            params = {"per_page": 100}
            if from_date:
                params["after"] = from_date

            response = self.client.get(f"{self.base_url}/users/{user_id}/events", params=params)
            response.raise_for_status()

            return response.json()

        except httpx.RequestError as e:
            self.logger.error(f"Failed to fetch activity for user {user_id}: {e}")
            return []
        except httpx.HTTPStatusError as e:
            self.logger.error(f"HTTP error for user activity {user_id}: {e.response.status_code}")
            return []

    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


def main():
    """Example usage of UserDataFetcher."""
    import os
    import sys

    token = os.getenv("GITLAB_TOKEN")
    if not token:
        print("Error: GITLAB_TOKEN environment variable not set")
        sys.exit(1)

    username = sys.argv[1] if len(sys.argv) > 1 else "octocat"

    with UserDataFetcher(token, verbose=True) as fetcher:
        user_info = fetcher.get_user_details(username)
        if user_info:
            print(json.dumps(user_info, indent=2))

            # Get recent activity
            activity = fetcher.get_user_activity(user_info["id"])
            print(f"\nRecent activity ({len(activity)} events):")
            for event in activity[:5]:  # Show first 5 events
                action_name = event.get("action_name", "unknown")
                created_at = event.get("created_at", "unknown")
                print(f"- {action_name} on {created_at}")
        else:
            print(f"User '{username}' not found")


if __name__ == "__main__":
    main()
