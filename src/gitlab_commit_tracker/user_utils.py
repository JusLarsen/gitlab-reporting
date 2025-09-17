"""Common utilities for user data handling."""

import json
import os
from pathlib import Path
from typing import Any

from .exceptions import ConfigurationError
from .models import User


def load_users_from_file(file_path: str = "users.json") -> list[dict[str, Any]]:
    """Load raw user data from JSON file with fallback paths."""
    # Try to find users.json in current directory or parent
    if not os.path.exists(file_path) and os.path.exists(f"../{file_path}"):
        file_path = f"../{file_path}"

    try:
        with open(file_path, encoding="utf-8-sig") as f:
            data = json.load(f)

        if "users" not in data:
            raise ConfigurationError("Users file must contain 'users' array")

        users_data = data["users"]
        if not isinstance(users_data, list):
            raise ConfigurationError("Users field must be an array")
        return users_data

    except FileNotFoundError:
        raise ConfigurationError(f"Users file not found: {file_path}")
    except json.JSONDecodeError as e:
        raise ConfigurationError(f"Invalid JSON in users file: {e}")
    except Exception as e:
        raise ConfigurationError(f"Error loading users file: {e}")


def load_users_as_objects(file_path: str = "users.json") -> list[User]:
    """Load users as User objects with validation."""
    raw_users = load_users_from_file(file_path)
    users = []

    for user_data in raw_users:
        if "username" not in user_data:
            raise ConfigurationError("User entry missing required field: username")

        user = User(
            username=user_data["username"],
            resource_category=user_data.get("resource_category", "Unknown"),
            team=user_data.get("team", "Unknown"),
        )
        users.append(user)

    return users


def load_users_as_dict(file_path: str = "users.json") -> dict[str, User]:
    """Load users as a dictionary keyed by username."""
    users = load_users_as_objects(file_path)
    return {user.username: user for user in users}


def save_users_to_file(users: list[dict[str, Any]], file_path: str = "users.json") -> None:
    """Save users data to JSON file."""
    data = {"users": users}

    # Create parent directory if it doesn't exist
    Path(file_path).parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, "w") as f:
        json.dump(data, f, indent=2)


def get_usernames_list(file_path: str = "users.json") -> list[str]:
    """Get just the list of usernames from the users file."""
    raw_users = load_users_from_file(file_path)
    return [user["username"] for user in raw_users]
