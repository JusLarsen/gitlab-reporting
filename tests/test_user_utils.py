"""Test user utilities for edge cases and error handling."""

import json

import pytest

from gitlab_commit_tracker.exceptions import ConfigurationError
from gitlab_commit_tracker.user_utils import (
    get_usernames_list,
    load_users_as_dict,
    load_users_as_objects,
    load_users_from_file,
    save_users_to_file,
)


class TestUserUtils:
    """Test user utility functions for quality and edge cases."""

    def test_load_valid_users_file(self, temp_users_file):
        """Test loading a valid users file."""
        users = load_users_from_file(str(temp_users_file))

        assert len(users) == 3
        assert users[0]["username"] == "alice"
        assert users[1]["resource_category"] == "Contractor"
        assert "team" not in users[2]  # Missing optional field

    def test_load_missing_file(self):
        """Test loading a non-existent file."""
        with pytest.raises(ConfigurationError, match="Users file not found"):
            load_users_from_file("nonexistent.json")

    def test_load_invalid_json(self, tmp_path):
        """Test loading malformed JSON file."""
        bad_json_file = tmp_path / "bad.json"
        bad_json_file.write_text("{invalid json")

        with pytest.raises(ConfigurationError, match="Invalid JSON"):
            load_users_from_file(str(bad_json_file))

    def test_load_json_without_users_key(self, tmp_path):
        """Test JSON file missing 'users' key."""
        no_users_file = tmp_path / "no_users.json"
        no_users_file.write_text('{"other_data": []}')

        with pytest.raises(ConfigurationError, match="must contain 'users' array"):
            load_users_from_file(str(no_users_file))

    def test_load_empty_users_array(self, tmp_path):
        """Test JSON file with empty users array."""
        empty_file = tmp_path / "empty.json"
        empty_file.write_text('{"users": []}')

        users = load_users_from_file(str(empty_file))
        assert users == []

    def test_utf8_bom_handling(self, tmp_path):
        """Test handling of UTF-8 BOM in JSON files."""
        bom_file = tmp_path / "bom.json"
        # UTF-8 BOM + JSON content
        content = '\ufeff{"users": [{"username": "test"}]}'
        bom_file.write_text(content, encoding="utf-8")

        users = load_users_from_file(str(bom_file))
        assert len(users) == 1
        assert users[0]["username"] == "test"

    def test_unicode_usernames(self, tmp_path):
        """Test handling of unicode characters in usernames."""
        unicode_file = tmp_path / "unicode.json"
        data = {
            "users": [
                {"username": "José_María"},
                {"username": "用户名"},
                {"username": "user🚀"},
                {"username": "test@domain.com"},
            ]
        }
        unicode_file.write_text(json.dumps(data), encoding="utf-8")

        users = load_users_from_file(str(unicode_file))
        assert len(users) == 4
        assert users[0]["username"] == "José_María"
        assert users[1]["username"] == "用户名"
        assert users[2]["username"] == "user🚀"

    def test_load_users_as_objects(self, temp_users_file):
        """Test converting raw users to User objects."""
        users = load_users_as_objects(str(temp_users_file))

        assert len(users) == 3
        assert users[0].username == "alice"
        assert users[0].resource_category == "Employee"
        assert users[0].team == "Frontend"

        # Test defaults for missing fields
        assert users[2].username == "charlie"
        assert users[2].resource_category == "Unknown"
        assert users[2].team == "Unknown"

    def test_users_missing_username(self, tmp_path):
        """Test users without required username field."""
        bad_users_file = tmp_path / "bad_users.json"
        data = {
            "users": [
                {"resource_category": "Employee"},  # Missing username
                {"username": "valid_user"},
            ]
        }
        bad_users_file.write_text(json.dumps(data))

        with pytest.raises(ConfigurationError, match="missing required field: username"):
            load_users_as_objects(str(bad_users_file))

    def test_load_users_as_dict(self, temp_users_file):
        """Test loading users as dictionary keyed by username."""
        users_dict = load_users_as_dict(str(temp_users_file))

        assert len(users_dict) == 3
        assert "alice" in users_dict
        assert "bob" in users_dict
        assert "charlie" in users_dict

        assert users_dict["alice"].team == "Frontend"
        assert users_dict["bob"].resource_category == "Contractor"

    def test_save_users_to_file(self, tmp_path):
        """Test saving users to JSON file."""
        users_data = [{"username": "test1", "team": "A"}, {"username": "test2", "team": "B"}]

        output_file = tmp_path / "output.json"
        save_users_to_file(users_data, str(output_file))

        # Verify file was created and has correct content
        assert output_file.exists()

        with open(output_file) as f:
            saved_data = json.load(f)

        assert "users" in saved_data
        assert len(saved_data["users"]) == 2
        assert saved_data["users"][0]["username"] == "test1"

    def test_save_creates_parent_directories(self, tmp_path):
        """Test that save_users_to_file creates parent directories."""
        deep_path = tmp_path / "level1" / "level2" / "output.json"
        users_data = [{"username": "test"}]

        save_users_to_file(users_data, str(deep_path))

        assert deep_path.exists()
        assert deep_path.parent.exists()

    def test_get_usernames_list(self, temp_users_file):
        """Test extracting just usernames from users file."""
        usernames = get_usernames_list(str(temp_users_file))

        assert usernames == ["alice", "bob", "charlie"]

    def test_very_large_users_file(self, tmp_path):
        """Test handling of large users files."""
        # Create file with many users
        large_data = {
            "users": [{"username": f"user_{i:05d}", "team": f"team_{i % 10}"} for i in range(1000)]
        }

        large_file = tmp_path / "large.json"
        large_file.write_text(json.dumps(large_data))

        users = load_users_from_file(str(large_file))
        assert len(users) == 1000

        usernames = get_usernames_list(str(large_file))
        assert len(usernames) == 1000
        assert usernames[0] == "user_00000"
        assert usernames[-1] == "user_00999"

    def test_fallback_path_resolution(self, tmp_path, monkeypatch):
        """Test fallback to parent directory for users.json."""
        # Change to a subdirectory
        subdir = tmp_path / "subdir"
        subdir.mkdir()
        monkeypatch.chdir(subdir)

        # Create users.json in parent directory
        parent_users_file = tmp_path / "users.json"
        data = {"users": [{"username": "parent_user"}]}
        parent_users_file.write_text(json.dumps(data))

        # Should find the file in parent directory
        users = load_users_from_file("users.json")
        assert len(users) == 1
        assert users[0]["username"] == "parent_user"
