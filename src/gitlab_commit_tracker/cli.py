"""Command-line interface for GitLab Commit Tracker."""

import json
import logging
import sys
import traceback
from datetime import date
from pathlib import Path
from typing import Any

import click
from dateutil.parser import parse as parse_date
from dotenv import load_dotenv

from .config_loader import ConfigLoader
from .data_processor import DataProcessor
from .exceptions import GitLabTrackerError
from .gitlab_client import GitLabClient

# Load environment variables from .env files before Click processes decorators
load_dotenv()  # Load .env
load_dotenv(".env.local")  # Load .env.local (takes precedence)


def _setup_logging(verbose: bool) -> None:
    """Configure application logging."""
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )


def _validate_required_params(token: str, date_from: str, date_to: str) -> None:
    """Validate that required parameters are provided."""
    if not token:
        click.echo(
            "Error: GitLab token is required. Set GITLAB_TOKEN environment variable or use --token",
            err=True,
        )
        sys.exit(1)

    if not date_from:
        click.echo(
            "Error: Start date is required. "
            "Set GITLAB_DATE_FROM environment variable or use --date-from",
            err=True,
        )
        sys.exit(1)

    if not date_to:
        click.echo(
            "Error: End date is required. Set GITLAB_DATE_TO environment variable or use --date-to",
            err=True,
        )
        sys.exit(1)


def _parse_and_validate_dates(date_from: str, date_to: str) -> tuple[date, date]:
    """Parse and validate date parameters."""
    try:
        start_date = parse_date(date_from).date()
        end_date = parse_date(date_to).date()
    except ValueError as e:
        click.echo(f"Error: Invalid date format - {e}", err=True)
        sys.exit(1)

    if start_date > end_date:
        click.echo("Error: Start date must be before end date", err=True)
        sys.exit(1)

    return start_date, end_date


def _create_users_data_structure(users: list[str]) -> dict:
    """Create users data structure for JSON output."""
    return {
        "users": [
            {"username": user, "resource_category": "Unknown", "team": "Unknown"} for user in users
        ]
    }


def _handle_user_discovery(client: GitLabClient) -> None:
    """Handle the --discover-users mode."""
    logger = logging.getLogger(__name__)
    logger.info("Discovering users...")

    users = client.discover_users()
    users_data = _create_users_data_structure(users)

    # Create outputs directory if it doesn't exist
    Path("outputs").mkdir(exist_ok=True)

    output_file = "outputs/discovered_users.json"
    with open(output_file, "w") as f:
        json.dump(users_data, f, indent=2)

    click.echo(f"Discovered {len(users)} users and saved to {output_file}")


def _handle_missing_users_file(client: GitLabClient, users_path: Path) -> None:
    """Handle missing users.json file by auto-discovering users."""
    click.echo(f"Users file '{users_path}' not found. Auto-discovering users...")

    discovered_users = client.discover_users()
    if not discovered_users:
        click.echo(
            "Error: No users could be discovered. Please check your token permissions.", err=True
        )
        sys.exit(1)

    users_data = {"users": [{"username": user} for user in discovered_users]}

    with open(users_path, "w") as f:
        json.dump(users_data, f, indent=2)

    click.echo(f"Created {users_path} with {len(discovered_users)} discovered users.")
    click.echo(f"Please edit {users_path} to add resource_category and team info, then re-run.")


def _process_single_user(
    client: GitLabClient,
    username: str,
    start_date: date,
    end_date: date,
    merges_output: str,
    commits_output: str,
    merges_only: bool,
    commits_only: bool,
    groups_config: list[dict[str, Any]] | None,
    verbose: bool,
) -> None:
    """Process and generate reports for a single user without users.json file."""
    from .models import User

    processor = DataProcessor(client, verbose=verbose)

    # Create a temporary user with unknown resource category and team
    single_user_data = User(username=username, resource_category="Unknown", team="Unknown")

    # Determine what to generate
    generate_merges = not commits_only
    generate_commits = not merges_only

    if generate_merges:
        # Get merge requests for single user
        merge_requests = client.get_merge_requests_sync([username], start_date, end_date)

        # Transform to records
        merge_records = []
        for mr in merge_requests:
            record = processor.transformer.merge_request_to_record(mr, single_user_data)
            merge_records.append(record)

        processor.write_csv(merge_records, Path(merges_output))
        click.echo(
            f"Successfully generated {merges_output} with "
            f"{len(merge_records)} merge records for {username}"
        )

    if generate_commits:
        # Get commits for single user
        commits = client.get_commits_sync([username], start_date, end_date, groups_config)

        # Transform to records
        commit_records = []
        for commit in commits:
            record = processor.transformer.commit_to_record(commit, single_user_data)
            commit_records.append(record)

        processor.write_commit_csv(commit_records, Path(commits_output))
        click.echo(
            f"Successfully generated {commits_output} with "
            f"{len(commit_records)} commit records for {username}"
        )


def _process_and_generate_reports(
    client: GitLabClient,
    users_path: Path,
    start_date: date,
    end_date: date,
    merges_output: str,
    commits_output: str,
    merges_only: bool,
    commits_only: bool,
    group_list: list[str] | None,
    verbose: bool,
) -> None:
    """Process merge requests and/or commits and generate CSV reports (legacy function)."""
    processor = DataProcessor(client, verbose=verbose)

    # Determine what to generate
    generate_merges = not commits_only
    generate_commits = not merges_only

    if generate_merges:
        merge_records = processor.process_merge_requests(
            users_file=users_path, start_date=start_date, end_date=end_date
        )
        processor.write_csv(merge_records, Path(merges_output))
        click.echo(
            f"Successfully generated {merges_output} with {len(merge_records)} merge records"
        )

    if generate_commits:
        commit_records = processor.process_commits(
            users_file=users_path, start_date=start_date, end_date=end_date, group_list=group_list
        )
        processor.write_commit_csv(commit_records, Path(commits_output))
        click.echo(
            f"Successfully generated {commits_output} with {len(commit_records)} commit records"
        )


def _process_and_generate_reports_with_config(
    client: GitLabClient,
    users_config: dict,
    start_date: date,
    end_date: date,
    merges_output: str,
    commits_output: str,
    merges_only: bool,
    commits_only: bool,
    groups_config: list[dict[str, Any]] | None,
    verbose: bool,
) -> None:
    """Process merge requests and/or commits using config data directly."""
    processor = DataProcessor(client, verbose=verbose)

    # Determine what to generate
    generate_merges = not commits_only
    generate_commits = not merges_only

    if generate_merges:
        merge_records = processor.process_merge_requests_with_config(
            users_config=users_config, start_date=start_date, end_date=end_date
        )
        processor.write_csv(merge_records, Path(merges_output))
        click.echo(
            f"Successfully generated {merges_output} with {len(merge_records)} merge records"
        )

    if generate_commits:
        commit_records = processor.process_commits_with_config(
            users_config=users_config,
            start_date=start_date,
            end_date=end_date,
            groups_config=groups_config,
        )
        processor.write_commit_csv(commit_records, Path(commits_output))
        click.echo(
            f"Successfully generated {commits_output} with {len(commit_records)} commit records"
        )


@click.command()
@click.option(
    "--token",
    envvar="GITLAB_TOKEN",
    help="GitLab personal access token (or set GITLAB_TOKEN env var)",
)
@click.option(
    "--date-from",
    envvar="GITLAB_DATE_FROM",
    help="Start date in YYYY-MM-DD format (or set GITLAB_DATE_FROM env var)",
)
@click.option(
    "--date-to",
    envvar="GITLAB_DATE_TO",
    help="End date in YYYY-MM-DD format (or set GITLAB_DATE_TO env var)",
)
@click.option(
    "--users-file",
    envvar="GITLAB_USERS_FILE",
    help="Path to users JSON file (overrides config/users.json, or set GITLAB_USERS_FILE env var)",
)
@click.option(
    "--single-user",
    help="Process commits/merges for a single GitLab username (bypasses users file)",
)
@click.option(
    "--groups",
    help="Comma-separated list of GitLab groups to limit search (overrides config/groups.json)",
)
@click.option(
    "--merges-output",
    envvar="GITLAB_MERGES_OUTPUT",
    default="outputs/gitlab_merges.csv",
    help="Output CSV file for merges (default: outputs/gitlab_merges.csv)",
)
@click.option(
    "--commits-output",
    envvar="GITLAB_COMMITS_OUTPUT",
    default="outputs/gitlab_commits.csv",
    help="Output CSV file for commits (default: outputs/gitlab_commits.csv)",
)
@click.option(
    "--merges-only",
    is_flag=True,
    help="Generate only merge requests CSV (faster)",
)
@click.option(
    "--commits-only",
    is_flag=True,
    help="Generate only commits CSV (faster)",
)
@click.option(
    "--discover-users",
    is_flag=True,
    help="Discover all accessible users and output to JSON",
)
@click.option(
    "--verbose",
    envvar="GITLAB_VERBOSE",
    is_flag=True,
    help="Enable verbose logging (or set GITLAB_VERBOSE env var)",
)
def main(
    token: str,
    date_from: str,
    date_to: str,
    users_file: str,
    single_user: str,
    groups: str,
    merges_output: str,
    commits_output: str,
    merges_only: bool,
    commits_only: bool,
    discover_users: bool,
    verbose: bool,
) -> None:
    """Generate CSV reports of GitLab merge requests and commits."""
    try:
        _setup_logging(verbose)
        _validate_required_params(token, date_from, date_to)
        start_date, end_date = _parse_and_validate_dates(date_from, date_to)

        client = GitLabClient(token, verbose=verbose)

        # Handle user discovery mode
        if discover_users:
            _handle_user_discovery(client)
            return

        # Validate mutually exclusive flags
        if merges_only and commits_only:
            click.echo("Error: --merges-only and --commits-only cannot be used together", err=True)
            sys.exit(1)

        # Initialize configuration loader
        config_loader = ConfigLoader(verbose=verbose)
        config_loader.ensure_config_dir_exists()

        # Load groups configuration (CLI flags override config files)
        groups_config = config_loader.load_groups_config(groups)

        # Handle single user mode vs users file mode
        if single_user:
            _process_single_user(
                client,
                single_user,
                start_date,
                end_date,
                merges_output,
                commits_output,
                merges_only,
                commits_only,
                groups_config,
                verbose,
            )
        else:
            # Load users configuration (CLI flag overrides config file)
            users_config = config_loader.load_users_config(users_file)

            if not users_config.get("users"):
                # Auto-discover users if config is empty
                if not users_file:
                    # Use default config location for auto-population
                    users_path = config_loader.config_dir / "users.json"
                else:
                    users_path = Path(users_file)

                _handle_missing_users_file(client, users_path)
                return

            # Process data and generate reports using config
            _process_and_generate_reports_with_config(
                client,
                users_config,
                start_date,
                end_date,
                merges_output,
                commits_output,
                merges_only,
                commits_only,
                groups_config,
                verbose,
            )

    except GitLabTrackerError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        if verbose:
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
