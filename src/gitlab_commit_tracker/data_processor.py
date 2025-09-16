"""Data processing and CSV output functionality."""

import csv
import json
import logging
from datetime import date
from pathlib import Path
from typing import Dict, List

from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
)

from .exceptions import ConfigurationError, ValidationError
from .gitlab_client import GitLabClient
from .models import CommitRecord, MergeRequest, User, UsersConfig


class DataProcessor:
    """Process GitLab data and generate CSV reports."""

    def __init__(self, gitlab_client: GitLabClient, verbose: bool = False):
        self.gitlab_client = gitlab_client
        self.verbose = verbose
        self.logger = logging.getLogger(__name__)
        self.console = Console()

    def _load_users_config(self, users_file: Path) -> Dict[str, User]:
        """Load and validate users configuration file."""
        try:
            with open(users_file) as f:
                data = json.load(f)

            # Validate structure
            if "users" not in data:
                raise ConfigurationError("Users file must contain 'users' array")

            users_config = UsersConfig(users=[])

            for user_data in data["users"]:
                required_fields = ["username", "resource_category", "team"]
                for field in required_fields:
                    if field not in user_data:
                        raise ConfigurationError(
                            f"User entry missing required field: {field}"
                        )

                user = User(
                    username=user_data["username"],
                    resource_category=user_data["resource_category"],
                    team=user_data["team"]
                )
                users_config.users.append(user)

            # Create lookup dictionary
            users_dict = {user.username: user for user in users_config.users}

            if self.verbose:
                self.logger.info(f"Loaded {len(users_dict)} users from {users_file}")

            return users_dict

        except FileNotFoundError:
            raise ConfigurationError(f"Users file not found: {users_file}")
        except json.JSONDecodeError as e:
            raise ConfigurationError(f"Invalid JSON in users file: {e}")
        except Exception as e:
            raise ConfigurationError(f"Error loading users file: {e}")

    def _merge_request_to_record(self, mr: MergeRequest, user: User) -> CommitRecord:
        """Convert merge request and user data to CSV record."""
        return CommitRecord(
            developer=mr.author_username,
            project=mr.project_name,
            branch=mr.target_branch,
            resource_category=user.resource_category,
            team=user.team,
            merged_feature=1,  # Always 1 as per spec
            merged_date=mr.merged_at.date().isoformat()  # YYYY-MM-DD format
        )

    def process_merge_requests(
        self,
        users_file: Path,
        start_date: date,
        end_date: date
    ) -> List[CommitRecord]:
        """Process merge requests and return CSV records."""

        # Load users configuration
        users_dict = self._load_users_config(users_file)
        usernames = list(users_dict.keys())

        if not usernames:
            raise ValidationError("No users found in configuration file")

        # Get merge requests from GitLab
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=self.console,
            transient=True
        ) as progress:

            task = progress.add_task(
                f"Fetching merge requests for {len(usernames)} users...",
                total=None
            )

            merge_requests = self.gitlab_client.get_merge_requests_sync(
                usernames=usernames,
                start_date=start_date,
                end_date=end_date
            )

            progress.update(task, completed=True)

        # Process merge requests into CSV records
        records = []
        unknown_users = set()

        for mr in merge_requests:
            if mr.author_username in users_dict:
                user = users_dict[mr.author_username]
                record = self._merge_request_to_record(mr, user)
                records.append(record)
            else:
                unknown_users.add(mr.author_username)

        # Log warnings for unknown users
        if unknown_users:
            for username in sorted(unknown_users):
                self.logger.warning(
                    f"User '{username}' not found in configuration file"
                )

        if self.verbose:
            self.logger.info(
                f"Processed {len(merge_requests)} merge requests "
                f"into {len(records)} records"
            )
            if unknown_users:
                self.logger.info(
                    f"Found {len(unknown_users)} users not in configuration"
                )

        return records

    def write_csv(self, records: List[CommitRecord], output_file: Path) -> None:
        """Write CSV records to file."""
        if not records:
            self.logger.warning("No records to write")
            return

        try:
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)

                # Write header
                writer.writerow([
                    "Developer",
                    "Project",
                    "Branch",
                    "Resource Category",
                    "Team",
                    "MergedFeature",
                    "MergedDate"
                ])

                # Write data rows
                for record in records:
                    writer.writerow([
                        record.developer,
                        record.project,
                        record.branch,
                        record.resource_category,
                        record.team,
                        record.merged_feature,
                        record.merged_date
                    ])

            if self.verbose:
                self.logger.info(
                    f"Successfully wrote {len(records)} records to {output_file}"
                )

        except Exception as e:
            raise ValidationError(f"Error writing CSV file: {e}")

