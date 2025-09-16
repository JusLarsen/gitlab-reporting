# GitLab Commit Tracker - Requirements Specification

## Objective
Build a Python CLI tool that generates CSV reports of merged GitLab merge requests, organized by developer, project, and branch for any date range.

## Core Requirements

### Input
- **Authentication**: GitLab personal access token (read-only permissions)
- **User Reference**: JSON file containing username, resource category, and team mappings
- **Date Range**: Any start and end date (tool must handle large ranges efficiently)

### Output
- **Format**: CSV file with exact schema:
  ```csv
  Developer,Project,Branch,Resource Category,Team,MergedFeature,MergedDate
  john.doe,my-project,main,Employee,Mobile,1,2024-04-15
  ```
- **Granularity**: One row per merged merge request per developer
- **Date Format**: YYYY-MM-DD (strip time from GitLab's timestamp)

### Data Source
- **API**: GitLab.com GraphQL API (`https://gitlab.com/api/graphql`)
- **Query Target**: Merged merge requests only, authored by specified users
- **Required Fields**: author username, project name, target branch, merge date

## Business Logic

### Core Rules
1. Only include merge requests that are **merged** (not closed/open)
2. Only include merge requests **authored** by users in the reference file
3. Filter by merge date within the specified date range
4. Each merged MR generates exactly one output row
5. Users not in reference file should be logged as warnings but not fail the process

### User Reference File Format
```json
{
  "users": [
    {
      "username": "john.doe",
      "resource_category": "Employee", 
      "team": "Mobile"
    }
  ]
}
```

### Date Range Handling
- Support any date range (days to years)
- Use efficient pagination to avoid API timeouts
- Handle large datasets without memory issues

## Technical Constraints

### Environment
- **Language**: Python 3.8+
- **Package Manager**: uv for dependency management
- **Project Structure**: Standard Python package with pyproject.toml

### API Integration
- **GraphQL Query**: Based on the working query pattern:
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
- **Authentication**: Bearer token in Authorization header
- **Pagination**: Handle cursor-based pagination for large result sets

### Performance Requirements
- Handle 100+ users efficiently
- Support date ranges up to multiple years  
- Memory usage should be reasonable (streaming preferred for large outputs)
- Provide progress indication for long-running operations

## CLI Interface Requirements

### Required Arguments
- `--token` or `GITLAB_TOKEN` environment variable
- `--date-from YYYY-MM-DD`
- `--date-to YYYY-MM-DD`

### Optional Arguments
- `--users-file` (default: users.json)
- `--output` (default: gitlab_commits.csv)
- `--discover-users` (optional user discovery mode)
- `--verbose` (debug logging)

### Usage Examples
```bash
# Quarterly report
uv run gitlab-commit-tracker --token $TOKEN --date-from 2024-04-01 --date-to 2024-06-30

# Annual report  
uv run gitlab-commit-tracker --token $TOKEN --date-from 2024-01-01 --date-to 2024-12-31

# Discover users
uv run gitlab-commit-tracker --token $TOKEN --discover-users
```

## Error Handling Requirements
- Clear error messages for authentication failures
- Graceful handling of API rate limits
- Warnings for users not found in reference file
- Validation of date ranges and file formats
- Network error resilience with retry logic

## Optional Features
- **User Discovery**: Query GitLab API to discover all accessible users and output to JSON
- **Progress Reporting**: Show progress for long-running operations
- **Batch Processing**: Efficiently handle large user lists through batching

## Success Criteria
- Generate accurate CSV matching the exact schema
- Handle quarterly reports (100 users) in under 5 minutes
- Support any date range without timeouts or memory issues
- Provide clear error messages and logging
- Work reliably with GitLab.com's API rate limits

## Dependencies
- Must use uv for package management
- Prefer well-established libraries (requests, click, etc.)
- Include development dependencies for testing and code quality

## Non-Requirements
- No GUI needed - CLI only
- No database persistence required
- No real-time updates - batch processing only
- No user management beyond the reference file
