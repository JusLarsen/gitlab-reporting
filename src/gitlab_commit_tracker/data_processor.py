"""Data processing orchestration."""

import logging
from datetime import date
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
)

from .csv_writer import CSVWriter
from .data_transformer import DataTransformer
from .exceptions import ValidationError
from .gitlab_client import GitLabClient
from .models import CommitRecord, IndividualCommitRecord
from .user_utils import load_users_as_dict


class DataProcessor:
    """Process GitLab data and generate CSV reports."""

    def __init__(self, gitlab_client: GitLabClient, verbose: bool = False):
        self.gitlab_client = gitlab_client
        self.verbose = verbose
        self.logger = logging.getLogger(__name__)
        self.console = Console()
        self.transformer = DataTransformer()
        self.csv_writer = CSVWriter(verbose)

    def process_merge_requests(
        self, users_file: Path, start_date: date, end_date: date
    ) -> list[CommitRecord]:
        """Process merge requests and return CSV records."""

        # Load users configuration
        users_dict = load_users_as_dict(str(users_file))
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
            transient=True,
        ) as progress:
            task = progress.add_task(
                f"Fetching merge requests for {len(usernames)} users...", total=None
            )

            merge_requests = self.gitlab_client.get_merge_requests_sync(
                usernames=usernames, start_date=start_date, end_date=end_date
            )

            progress.update(task, completed=True)

        # Process merge requests into CSV records
        records = []
        unknown_users = set()

        for mr in merge_requests:
            if mr.author_username in users_dict:
                user = users_dict[mr.author_username]
                record = self.transformer.merge_request_to_record(mr, user)
                records.append(record)
            else:
                unknown_users.add(mr.author_username)

        # Log warnings for unknown users
        if unknown_users:
            for username in sorted(unknown_users):
                self.logger.warning(f"User '{username}' not found in configuration file")

        if self.verbose:
            self.logger.info(
                f"Processed {len(merge_requests)} merge requests into {len(records)} records"
            )
            if unknown_users:
                self.logger.info(f"Found {len(unknown_users)} users not in configuration")

        return records

    def process_commits(
        self, users_file: Path, start_date: date, end_date: date, group_list: list[str] | None = None
    ) -> list[IndividualCommitRecord]:
        """Process commits and return CSV records."""

        # Load users configuration
        users_dict = load_users_as_dict(str(users_file))
        usernames = list(users_dict.keys())

        if not usernames:
            raise ValidationError("No users found in configuration file")

        # Get commits from GitLab
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=self.console,
            transient=True,
        ) as progress:
            task = progress.add_task(
                f"Fetching commits for {len(usernames)} users...", total=None
            )

            commits = self.gitlab_client.get_commits_sync(
                usernames=usernames, start_date=start_date, end_date=end_date
            )

            progress.update(task, completed=True)

        # Process commits into CSV records
        records = []
        unknown_users = set()

        for commit in commits:
            if commit.author_username in users_dict:
                user = users_dict[commit.author_username]
                record = self.transformer.commit_to_record(commit, user)
                records.append(record)
            else:
                unknown_users.add(commit.author_username)

        # Log warnings for unknown users
        if unknown_users:
            for username in sorted(unknown_users):
                self.logger.warning(f"User '{username}' not found in configuration file")

        if self.verbose:
            self.logger.info(
                f"Processed {len(commits)} commits into {len(records)} records"
            )
            if unknown_users:
                self.logger.info(f"Found {len(unknown_users)} users not in configuration")

        return records

    def process_merge_requests_with_config(
        self, users_config: dict, start_date: date, end_date: date
    ) -> list[CommitRecord]:
        """Process merge requests using config data directly."""
        from .models import User

        # Convert config to users dict
        users_dict = {}
        for user_data in users_config.get("users", []):
            username = user_data["username"]
            user = User(
                username=username,
                resource_category=user_data.get("resource_category", "Unknown"),
                team=user_data.get("team", "Unknown")
            )
            users_dict[username] = user

        usernames = list(users_dict.keys())
        if not usernames:
            raise ValidationError("No users found in configuration")

        # Get merge requests from GitLab
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=self.console,
            transient=True,
        ) as progress:
            task = progress.add_task(
                f"Fetching merge requests for {len(usernames)} users...", total=None
            )

            merge_requests = self.gitlab_client.get_merge_requests_sync(
                usernames=usernames, start_date=start_date, end_date=end_date
            )

            progress.update(task, completed=True)

        # Process merge requests into CSV records
        records = []
        unknown_users = set()

        for mr in merge_requests:
            if mr.author_username in users_dict:
                user = users_dict[mr.author_username]
                record = self.transformer.merge_request_to_record(mr, user)
                records.append(record)
            else:
                unknown_users.add(mr.author_username)

        # Log warnings for unknown users
        if unknown_users:
            for username in sorted(unknown_users):
                self.logger.warning(f"User '{username}' not found in configuration")

        if self.verbose:
            self.logger.info(
                f"Processed {len(merge_requests)} merge requests into {len(records)} records"
            )
            if unknown_users:
                self.logger.info(f"Found {len(unknown_users)} users not in configuration")

        return records

    def process_commits_with_config(
        self, users_config: dict, start_date: date, end_date: date, groups_config: list[dict[str, Any]] | None = None
    ) -> list[IndividualCommitRecord]:
        """Process commits using config data directly."""
        from .models import User

        # Convert config to users dict
        users_dict = {}
        for user_data in users_config.get("users", []):
            username = user_data["username"]
            user = User(
                username=username,
                resource_category=user_data.get("resource_category", "Unknown"),
                team=user_data.get("team", "Unknown")
            )
            users_dict[username] = user

        usernames = list(users_dict.keys())
        if not usernames:
            raise ValidationError("No users found in configuration")

        # Get commits from GitLab
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=self.console,
            transient=True,
        ) as progress:
            task = progress.add_task(
                f"Fetching commits for {len(usernames)} users...", total=None
            )

            commits = self.gitlab_client.get_commits_sync(
                usernames=usernames, start_date=start_date, end_date=end_date, groups_config=groups_config
            )

            progress.update(task, completed=True)

        # Process commits into CSV records
        records = []
        unknown_users = set()

        for commit in commits:
            if commit.author_username in users_dict:
                user = users_dict[commit.author_username]
                record = self.transformer.commit_to_record(commit, user)
                records.append(record)
            else:
                unknown_users.add(commit.author_username)

        # Log warnings for unknown users
        if unknown_users:
            for username in sorted(unknown_users):
                self.logger.warning(f"User '{username}' not found in configuration")

        if self.verbose:
            self.logger.info(
                f"Processed {len(commits)} commits into {len(records)} records"
            )
            if unknown_users:
                self.logger.info(f"Found {len(unknown_users)} users not in configuration")

        return records

    def write_csv(self, records: list[CommitRecord], output_file: Path) -> None:
        """Write merge request CSV records to file."""
        self.csv_writer.write_csv(records, output_file)

    def write_commit_csv(self, records: list[IndividualCommitRecord], output_file: Path) -> None:
        """Write commit CSV records to file."""
        self.csv_writer.write_commit_csv(records, output_file)
