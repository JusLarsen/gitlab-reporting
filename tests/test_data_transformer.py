"""Test data transformation edge cases and quality scenarios."""

from datetime import date, datetime

from gitlab_commit_tracker.data_transformer import DataTransformer
from gitlab_commit_tracker.models import MergeRequest, User


class TestDataTransformer:
    """Test the DataTransformer class for edge cases and quality issues."""

    def setup_method(self):
        """Set up test fixtures."""
        self.transformer = DataTransformer()

    def test_quarter_calculation_edge_cases(self):
        """Test quarter calculation with edge cases."""
        test_cases = [
            (date(2024, 1, 1), "2024-Q1"),  # New Year's Day
            (date(2024, 3, 31), "2024-Q1"),  # End of Q1
            (date(2024, 4, 1), "2024-Q2"),  # Start of Q2
            (date(2024, 6, 30), "2024-Q2"),  # End of Q2
            (date(2024, 7, 1), "2024-Q3"),  # Start of Q3
            (date(2024, 9, 30), "2024-Q3"),  # End of Q3
            (date(2024, 10, 1), "2024-Q4"),  # Start of Q4
            (date(2024, 12, 31), "2024-Q4"),  # New Year's Eve
        ]

        for test_date, expected_quarter in test_cases:
            result = self.transformer.calculate_quarter(test_date)
            assert result == expected_quarter, f"Failed for date {test_date}"

    def test_leap_year_quarter_calculation(self):
        """Test quarter calculation in leap years."""
        # February 29th in leap year should be Q1
        leap_date = date(2024, 2, 29)
        result = self.transformer.calculate_quarter(leap_date)
        assert result == "2024-Q1"

    def test_merge_request_to_record_edge_cases(self):
        """Test merge request conversion with various edge cases."""
        # Test with minimum required data
        mr = MergeRequest(
            author_username="test",
            project_name="proj",
            target_branch="main",
            merged_at=datetime(2024, 6, 15, 14, 30),
        )

        user = User(username="test", resource_category="Employee", team="Engineering")

        record = self.transformer.merge_request_to_record(mr, user)

        assert record.developer == "test"
        assert record.project == "proj"
        assert record.branch == "main"
        assert record.resource_category == "Employee"
        assert record.team == "Engineering"
        assert record.merged_feature == 1
        assert record.merged_date == "2024-06-15"
        assert record.quarter == "2024-Q2"

    def test_unicode_and_special_characters(self):
        """Test handling of unicode and special characters in data."""
        mr = MergeRequest(
            author_username="josé_maría",
            project_name="项目-测试",
            target_branch="feature/fix-émojis-🚀",
            merged_at=datetime(2024, 1, 15),
        )

        user = User(username="josé_maría", resource_category="Employee", team="International-队")

        record = self.transformer.merge_request_to_record(mr, user)

        assert record.developer == "josé_maría"
        assert record.project == "项目-测试"
        assert record.branch == "feature/fix-émojis-🚀"
        assert record.team == "International-队"

    def test_very_long_field_values(self):
        """Test handling of very long field values."""
        long_name = "a" * 1000  # Very long username
        long_project = "project-" + "x" * 500
        long_branch = "feature/" + "b" * 200
        long_team = "team-" + "t" * 100

        mr = MergeRequest(
            author_username=long_name,
            project_name=long_project,
            target_branch=long_branch,
            merged_at=datetime(2024, 5, 1),
        )

        user = User(username=long_name, resource_category="Employee", team=long_team)

        # Should not crash with long values
        record = self.transformer.merge_request_to_record(mr, user)
        assert len(record.developer) == 1000
        assert record.quarter == "2024-Q2"

    def test_edge_case_dates(self):
        """Test various edge case dates."""
        edge_dates = [
            datetime(1970, 1, 1),  # Unix epoch
            datetime(2000, 12, 31),  # Y2K boundary
            datetime(2024, 2, 29),  # Leap day
            datetime(2100, 1, 1),  # Future date
        ]

        user = User("test", "Employee", "Engineering")

        for test_datetime in edge_dates:
            mr = MergeRequest("test", "proj", "main", test_datetime)
            record = self.transformer.merge_request_to_record(mr, user)

            # Should have valid quarter
            assert record.quarter.startswith(str(test_datetime.year))
            assert "Q" in record.quarter

            # Should have valid ISO date
            assert record.merged_date == test_datetime.date().isoformat()

    def test_empty_and_none_values(self):
        """Test handling of empty strings and edge values."""
        # Empty strings should be preserved
        mr = MergeRequest(
            author_username="", project_name="", target_branch="", merged_at=datetime(2024, 1, 1)
        )

        user = User(username="", resource_category="", team="")

        record = self.transformer.merge_request_to_record(mr, user)

        # Empty strings should be preserved, not converted to None
        assert record.developer == ""
        assert record.project == ""
        assert record.branch == ""
        assert record.resource_category == ""
        assert record.team == ""
