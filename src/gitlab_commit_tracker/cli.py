"""Command-line interface for GitLab Commit Tracker."""

import sys
from pathlib import Path

import click
from dateutil.parser import parse as parse_date

from .data_processor import DataProcessor
from .exceptions import GitLabTrackerError
from .gitlab_client import GitLabClient


@click.command()
@click.option(
    "--token",
    envvar="GITLAB_TOKEN",
    required=True,
    help="GitLab personal access token (or set GITLAB_TOKEN env var)",
)
@click.option(
    "--date-from",
    required=True,
    help="Start date in YYYY-MM-DD format",
)
@click.option(
    "--date-to",
    required=True,
    help="End date in YYYY-MM-DD format",
)
@click.option(
    "--users-file",
    default="users.json",
    help="Path to users JSON file (default: users.json)",
)
@click.option(
    "--output",
    default="gitlab_commits.csv",
    help="Output CSV file path (default: gitlab_commits.csv)",
)
@click.option(
    "--discover-users",
    is_flag=True,
    help="Discover all accessible users and output to JSON",
)
@click.option(
    "--verbose",
    is_flag=True,
    help="Enable verbose logging",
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
        # Set up logging level
        import logging
        logging.basicConfig(
            level=logging.DEBUG if verbose else logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s"
        )
        logger = logging.getLogger(__name__)

        # Validate dates
        try:
            start_date = parse_date(date_from).date()
            end_date = parse_date(date_to).date()
        except ValueError as e:
            click.echo(f"Error: Invalid date format - {e}", err=True)
            sys.exit(1)

        if start_date > end_date:
            click.echo("Error: Start date must be before end date", err=True)
            sys.exit(1)

        # Initialize GitLab client
        client = GitLabClient(token, verbose=verbose)

        # Handle user discovery mode
        if discover_users:
            logger.info("Discovering users...")
            users = client.discover_users()

            users_data = {
                "users": [
                    {
                        "username": user,
                        "resource_category": "Unknown",
                        "team": "Unknown"
                    }
                    for user in users
                ]
            }

            import json
            output_file = "discovered_users.json"
            with open(output_file, "w") as f:
                json.dump(users_data, f, indent=2)

            click.echo(f"Discovered {len(users)} users and saved to {output_file}")
            return

        # Validate users file exists
        users_path = Path(users_file)
        if not users_path.exists():
            click.echo(f"Error: Users file '{users_file}' not found", err=True)
            sys.exit(1)

        # Process data
        processor = DataProcessor(client, verbose=verbose)
        records = processor.process_merge_requests(
            users_file=users_path,
            start_date=start_date,
            end_date=end_date
        )

        # Write CSV output
        processor.write_csv(records, Path(output))

        click.echo(f"Successfully generated {output} with {len(records)} records")

    except GitLabTrackerError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

