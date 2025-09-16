# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python CLI tool called **GitLab Commit Tracker** that generates CSV reports of merged GitLab merge requests, organized by developer, project, and branch for any date range. The tool uses the GitLab GraphQL API to query merged MRs and outputs structured CSV data for analytics.

## Development Environment

- **Language**: Python 3.10+
- **Package Manager**: uv (modern Python package manager)
- **Project Structure**: Standard Python package with pyproject.toml

## Common Commands

```bash
# Install dependencies
uv sync

# Set up configuration (copy and edit .env file)
cp .env.example .env

# First run: auto-discovers users and creates users.json
uv run gitlab-commit-tracker

# Edit users.json to add resource categories and teams, then:
# Second run: generates the actual CSV report
uv run gitlab-commit-tracker

# Override specific options
uv run gitlab-commit-tracker --date-from 2024-04-01 --date-to 2024-06-30

# Run with all command line arguments
uv run gitlab-commit-tracker --token $GITLAB_TOKEN --date-from 2024-04-01 --date-to 2024-06-30 --output outputs/custom_report.csv

# Discover users mode (finds users from your accessible projects/groups)
uv run gitlab-commit-tracker --discover-users

# Run tests (when implemented)
uv run pytest

# Run linting (when implemented)
uv run ruff check
uv run ruff format

# Run type checking (when implemented)
uv run mypy src/
```

## Architecture & Design

### Core Components

1. **CLI Interface**: Command-line argument parsing with click or argparse
2. **GitLab API Client**: GraphQL client for GitLab.com API integration
3. **Data Processing**: Transform API responses to CSV format
4. **User Management**: Handle user reference file parsing and validation
5. **Output Generation**: CSV file creation with exact schema requirements

### Key Technical Requirements

- **API Integration**: Use GitLab GraphQL API with the proven query pattern from spec
- **Authentication**: Bearer token via --token argument or GITLAB_TOKEN environment variable
- **Pagination**: Handle cursor-based pagination for large result sets
- **Performance**: Support 100+ users with multi-year date ranges efficiently
- **Error Handling**: Graceful API failures, rate limiting, and validation

### Expected CSV Output Schema
```csv
Developer,Project,Branch,Resource Category,Team,MergedFeature,MergedDate
john.doe,my-project,main,Employee,Mobile,1,2024-04-15
```

### User Reference File Format
```json
{
  "users": [
    {
      "username": "john.doe",
      "resource_category": "Employee",
      "team": "Mobile"
    },
    {
      "username": "minimal.user"
    }
  ]
}
```

**Note**: Only `username` is required. Missing `resource_category` or `team` fields default to "Unknown".

### GraphQL Query Pattern
The core query structure should follow this working pattern from the spec:
```graphql
{
  users(usernames: ["user1", "user2"]) {
    nodes {
      username
      authoredMergeRequests(mergedAfter: "2024-03-31", mergedBefore: "2024-07-01") {
        nodes {
          targetBranch
          mergedAt
          project {
            name
          }
        }
      }
    }
  }
}
```

## Business Logic Rules

1. Only include merge requests that are **merged** (not closed/open)
2. Only include merge requests **authored** by users in the reference file
3. Filter by merge date within the specified date range
4. Each merged MR generates exactly one output row
5. Users not in reference file should be logged as warnings but not fail the process

## Project Structure (to be implemented)

```
gitlab-analytics/
├── pyproject.toml              # uv project configuration
├── src/
│   └── gitlab_commit_tracker/
│       ├── __init__.py
│       ├── cli.py              # CLI interface
│       ├── gitlab_client.py    # GraphQL API client
│       ├── data_processor.py   # Data transformation logic
│       └── models.py           # Data models
├── tests/
│   ├── test_cli.py
│   ├── test_gitlab_client.py
│   └── test_data_processor.py
├── users.json                  # Default user reference file
└── README.md
```

## Performance Considerations

- Handle large datasets without memory issues (streaming preferred)
- Provide progress indication for long-running operations
- Support date ranges up to multiple years
- Efficient batching for 100+ users
- Handle GitLab API rate limits gracefully

## Development Dependencies

Include these in pyproject.toml:
- **Runtime**: requests/httpx, click, python-dateutil
- **Development**: pytest, ruff, mypy, black (or similar tooling)
- **Optional**: rich (for progress bars), pydantic (for data validation)