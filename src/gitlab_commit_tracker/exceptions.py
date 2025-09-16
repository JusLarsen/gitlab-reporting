"""Custom exceptions for GitLab Commit Tracker."""


class GitLabTrackerError(Exception):
    """Base exception for GitLab Commit Tracker."""

    pass


class GitLabAPIError(GitLabTrackerError):
    """Exception raised for GitLab API errors."""

    pass


class ConfigurationError(GitLabTrackerError):
    """Exception raised for configuration errors."""

    pass


class ValidationError(GitLabTrackerError):
    """Exception raised for validation errors."""

    pass
