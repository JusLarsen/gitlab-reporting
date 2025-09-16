"""Command-line interface for GitLab Commit Tracker."""

import json
import logging
import sys
import traceback
from datetime import date
from pathlib import Path

import click
from dateutil.parser import parse as parse_date
from dotenv import load_dotenv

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


def _process_and_generate_report(
    client: GitLabClient,
    users_path: Path,
    start_date: date,
    end_date: date,
    output: str,
    verbose: bool,
) -> None:
    """Process merge requests and generate CSV report."""
    processor = DataProcessor(client, verbose=verbose)
    records = processor.process_merge_requests(
        users_file=users_path, start_date=start_date, end_date=end_date
    )

    processor.write_csv(records, Path(output))
    click.echo(f"Successfully generated {output} with {len(records)} records")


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
    default="users.json",
    help="Path to users JSON file (default: users.json, or set GITLAB_USERS_FILE env var)",
)
@click.option(
    "--output",
    envvar="GITLAB_OUTPUT_FILE",
    default="outputs/gitlab_commits.csv",
    help="Output CSV file path (default: outputs/gitlab_commits.csv, or set GITLAB_OUTPUT_FILE)",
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
    output: str,
    discover_users: bool,
    verbose: bool,
) -> None:
    """Generate CSV reports of GitLab merge requests."""
    try:
        _setup_logging(verbose)
        _validate_required_params(token, date_from, date_to)
        start_date, end_date = _parse_and_validate_dates(date_from, date_to)

        client = GitLabClient(token, verbose=verbose)

        # Handle user discovery mode
        if discover_users:
            _handle_user_discovery(client)
            return

        # Handle users file - auto-populate if missing
        users_path = Path(users_file)
        if not users_path.exists():
            _handle_missing_users_file(client, users_path)
            return

        # Process data and generate report
        _process_and_generate_report(client, users_path, start_date, end_date, output, verbose)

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
