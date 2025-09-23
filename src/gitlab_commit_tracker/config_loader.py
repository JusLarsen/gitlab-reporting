"""Configuration loader utility."""

import json
import logging
from pathlib import Path
from typing import Any


class ConfigLoader:
    """Load configuration from files with CLI flag overrides."""

    def __init__(self, config_dir: str = "config", verbose: bool = False):
        self.config_dir = Path(config_dir)
        self.verbose = verbose
        self.logger = logging.getLogger(__name__)

    def load_users_config(self, users_file: str | None = None) -> dict[str, Any]:
        """Load users configuration from file."""
        if users_file:
            # CLI override provided
            users_path = Path(users_file)
        else:
            # Use default config location
            users_path = self.config_dir / "users.json"

        if not users_path.exists():
            if self.verbose:
                self.logger.warning(f"Users config file not found: {users_path}")
            return {"users": []}

        try:
            with open(users_path) as f:
                config = json.load(f)
                if self.verbose:
                    self.logger.info(
                        f"Loaded {len(config.get('users', []))} users from {users_path}"
                    )
                return config
        except (json.JSONDecodeError, FileNotFoundError) as e:
            self.logger.error(f"Failed to load users config from {users_path}: {e}")
            return {"users": []}

    def load_groups_config(self, groups_cli: str | None = None) -> list[dict[str, Any]] | None:
        """Load groups configuration with per-group excluded paths.

        Returns list of group configs or None.
        """
        if groups_cli:
            # CLI override provided - parse comma-separated list
            groups = [g.strip() for g in groups_cli.split(",")]
            if self.verbose:
                self.logger.info(f"Using groups from CLI: {groups}")
            # Return simple format for CLI groups (no exclusions)
            return [{"name": group, "excluded_paths": []} for group in groups]

        # Try loading from config file
        groups_path = self.config_dir / "groups.json"
        if not groups_path.exists():
            if self.verbose:
                self.logger.info(
                    f"No groups config file found at {groups_path}, using all accessible projects"
                )
            return None

        try:
            with open(groups_path) as f:
                config = json.load(f)
                groups = config.get("groups", [])

                # Handle both old and new format
                if not groups:
                    return None

                # Check if it's the old simple format (list of strings)
                if isinstance(groups[0], str):
                    # Convert to new format
                    groups = [{"name": group, "excluded_paths": []} for group in groups]

                if self.verbose:
                    group_names = [g["name"] for g in groups]
                    self.logger.info(f"Loaded groups from config file: {group_names}")
                    for group in groups:
                        if group.get("excluded_paths"):
                            self.logger.info(
                                f"Group '{group['name']}' excludes: {group['excluded_paths']}"
                            )

                return groups
        except (json.JSONDecodeError, FileNotFoundError) as e:
            self.logger.error(f"Failed to load groups config from {groups_path}: {e}")
            return None

    def ensure_config_dir_exists(self) -> None:
        """Create config directory if it doesn't exist."""
        self.config_dir.mkdir(exist_ok=True)
        if self.verbose:
            self.logger.info(f"Config directory: {self.config_dir.absolute()}")
