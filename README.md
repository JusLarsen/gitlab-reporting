# GitLab Analytics

A Python CLI tool that generates CSV reports of GitLab merge requests and commits, organized by developer, project, and branch for any date range. Track both merged merge requests and individual commit activity across your GitLab projects.

## Installation

This project uses [uv](https://github.com/astral-sh/uv) for dependency management. Make sure you have uv installed.

```bash
# Install dependencies
uv sync

# Install development dependencies
uv sync --extra dev
```

## Configuration

### Environment Variables

The easiest way to configure the tool is with a `.env` file. Copy the example and customize:

```bash
cp .env.example .env
# Edit .env with your GitLab token and preferred defaults
```

Your `.env` file can contain:

```bash
# Required: GitLab Personal Access Token
GITLAB_TOKEN=your_gitlab_token_here

# Optional: Default date range
GITLAB_DATE_FROM=2024-01-01
GITLAB_DATE_TO=2024-12-31

# Optional: Default file paths
GITLAB_USERS_FILE=config/users.json
GITLAB_MERGES_OUTPUT=outputs/gitlab_merges.csv
GITLAB_COMMITS_OUTPUT=outputs/gitlab_commits.csv

# Optional: Enable verbose logging
GITLAB_VERBOSE=true
```

### Usage

Once configured with a `.env` file, you can run without any arguments:

```bash
# First run: auto-discovers users and creates users.json
uv run gitlab-commit-tracker

# Edit users.json to add resource categories and teams, then:
# Second run: generates the actual CSV report
uv run gitlab-commit-tracker

# Override specific options
uv run gitlab-commit-tracker --date-from 2024-04-01 --date-to 2024-06-30

# Or use command line arguments directly
uv run gitlab-commit-tracker --token YOUR_TOKEN --date-from 2024-04-01 --date-to 2024-06-30
```

### Options

All options can be set via command line arguments or environment variables:

- `--token` / `GITLAB_TOKEN`: GitLab personal access token
- `--date-from` / `GITLAB_DATE_FROM`: Start date in YYYY-MM-DD format
- `--date-to` / `GITLAB_DATE_TO`: End date in YYYY-MM-DD format
- `--users-file` / `GITLAB_USERS_FILE`: Path to users JSON file (default: `users.json`)
- `--output` / `GITLAB_OUTPUT_FILE`: Output CSV file path (default: `outputs/gitlab_commits.csv`)
- `--discover-users`: Discover all accessible users and output to JSON
- `--verbose` / `GITLAB_VERBOSE`: Enable verbose logging

### User Discovery

To discover users from your accessible projects and groups:

```bash
uv run gitlab-commit-tracker --discover-users
```

This will create an `outputs/discovered_users.json` file with users from:
- Projects you are a member of
- Groups you have access to

**Note**: The tool now discovers *relevant* users from your accessible projects and groups, not random public users.

### Users Configuration

The tool can automatically discover and create your `users.json` file:

#### **Automatic Setup (Recommended)**
```bash
# Just run the tool - it will auto-discover users if users.json doesn't exist
uv run gitlab-commit-tracker

# Edit the generated users.json to add resource categories and teams
# Then run again to generate the report
```

#### **Manual Setup**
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
    },
    {
      "username": "minimal.user"
    }
  ]
}
```

**Note**: Only `username` is required. If `resource_category` or `team` are not provided, they will default to "Unknown".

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