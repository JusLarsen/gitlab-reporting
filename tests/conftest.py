"""Pytest configuration and fixtures."""

from unittest.mock import Mock

import pytest

from gitlab_commit_tracker.models import MergeRequest, User


@pytest.fixture
def sample_user():
    """Sample user for testing."""
    return User(username="test_user", resource_category="Employee", team="Engineering")


@pytest.fixture
def sample_merge_request():
    """Sample merge request for testing."""
    from datetime import datetime

    return MergeRequest(
        author_username="test_user",
        project_name="test-project",
        target_branch="main",
        merged_at=datetime(2024, 3, 15, 10, 30),
    )


@pytest.fixture
def sample_users_data():
    """Sample users.json data structure."""
    return {
        "users": [
            {"username": "alice", "resource_category": "Employee", "team": "Frontend"},
            {"username": "bob", "resource_category": "Contractor", "team": "Backend"},
            {
                "username": "charlie"  # Missing optional fields
            },
        ]
    }


@pytest.fixture
def mock_gitlab_client():
    """Mock GitLab client for testing."""
    client = Mock()
    client.discover_users.return_value = ["alice", "bob", "charlie"]
    client.get_merge_requests_sync.return_value = []
    return client


@pytest.fixture
def temp_users_file(tmp_path, sample_users_data):
    """Create temporary users.json file."""
    import json

    users_file = tmp_path / "users.json"
    users_file.write_text(json.dumps(sample_users_data, indent=2))
    return users_file
