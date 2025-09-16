# GitLab Commit Tracker

A Python CLI tool that generates CSV reports of merged GitLab merge requests, organized by developer, project, and branch for any date range.

## Installation

This project uses [uv](https://github.com/astral-sh/uv) for dependency management. Make sure you have uv installed.

```bash
# Install dependencies
uv sync

# Install development dependencies
uv sync --extra dev
```

## Usage

### Basic Usage

```bash
# Generate report for a date range
uv run gitlab-commit-tracker --token YOUR_TOKEN --date-from 2024-04-01 --date-to 2024-06-30

# Use environment variable for token
export GITLAB_TOKEN="your_token_here"
uv run gitlab-commit-tracker --date-from 2024-01-01 --date-to 2024-12-31
```

### Options

- `--token`: GitLab personal access token (or set `GITLAB_TOKEN` environment variable)
- `--date-from`: Start date in YYYY-MM-DD format
- `--date-to`: End date in YYYY-MM-DD format
- `--users-file`: Path to users JSON file (default: `users.json`)
- `--output`: Output CSV file path (default: `gitlab_commits.csv`)
- `--discover-users`: Discover all accessible users and output to JSON
- `--verbose`: Enable verbose logging

### User Discovery

To discover users that you have access to:

```bash
uv run gitlab-commit-tracker --token YOUR_TOKEN --discover-users
```

This will create a `discovered_users.json` file that you can modify to create your users configuration.

### Users Configuration

Create a `users.json` file with the following structure:

```json
{
  "users": [
    {
      "username": "john.doe",
      "resource_category": "Employee",
      "team": "Mobile"
    },
    {
      "username": "jane.smith",
      "resource_category": "Contractor",
      "team": "Backend"
    }
  ]
}
```

See `users.json.example` for a complete example.

## Output Format

The tool generates a CSV file with the following columns:

- **Developer**: GitLab username
- **Project**: Project name
- **Branch**: Target branch of the merge request
- **Resource Category**: From users configuration
- **Team**: From users configuration
- **MergedFeature**: Always 1 (one record per merged MR)
- **MergedDate**: Date the MR was merged (YYYY-MM-DD format)

## GitLab Token

You need a GitLab personal access token with `read_api` scope. Create one at:
https://gitlab.com/-/profile/personal_access_tokens

## Development

```bash
# Install development dependencies
uv sync --extra dev

# Run tests
uv run pytest

# Run linting
uv run ruff check
uv run ruff format

# Run type checking
uv run mypy src/
```