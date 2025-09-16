"""Data models for GitLab commit tracking."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class User:
    """User information from reference file."""

    username: str
    resource_category: str
    team: str


@dataclass
class MergeRequest:
    """Merge request data from GitLab API."""

    author_username: str
    project_name: str
    target_branch: str
    merged_at: datetime


@dataclass
class CommitRecord:
    """Final CSV record combining user info and merge request data."""

    developer: str
    project: str
    branch: str
    resource_category: str
    team: str
    merged_feature: int  # Always 1 per the spec
    merged_date: str  # YYYY-MM-DD format
    quarter: str  # YYYY-QN format


@dataclass
class UsersConfig:
    """Configuration structure for users.json file."""

    users: list[User]
