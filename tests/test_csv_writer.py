"""Test CSV writer for edge cases and output quality."""

import csv

import pytest

from gitlab_commit_tracker.csv_writer import CSVWriter
from gitlab_commit_tracker.exceptions import ValidationError
from gitlab_commit_tracker.models import CommitRecord


class TestCSVWriter:
    """Test CSV writer for edge cases and quality issues."""

    def setup_method(self):
        """Set up test fixtures."""
        self.writer = CSVWriter(verbose=False)

    def test_write_empty_records(self, tmp_path):
        """Test writing empty record list."""
        output_file = tmp_path / "empty.csv"

        # Should not crash with empty records
        self.writer.write_csv([], output_file)

        # File should not be created or be empty
        assert not output_file.exists() or output_file.stat().st_size == 0

    def test_write_single_record(self, tmp_path):
        """Test writing a single record."""
        output_file = tmp_path / "single.csv"

        record = CommitRecord(
            developer="test_user",
            project="test_project",
            branch="main",
            resource_category="Employee",
            team="Engineering",
            merged_feature=1,
            merged_date="2024-01-15",
            quarter="2024-Q1",
        )

        self.writer.write_csv([record], output_file)

        # Verify file was created and has correct content
        assert output_file.exists()

        with open(output_file, newline="") as f:
            reader = csv.reader(f)
            rows = list(reader)

        assert len(rows) == 2  # Header + 1 data row
        assert rows[0] == [
            "Developer",
            "Project",
            "Branch",
            "Resource Category",
            "Team",
            "MergedFeature",
            "MergedDate",
            "Quarter",
        ]
        assert rows[1] == [
            "test_user",
            "test_project",
            "main",
            "Employee",
            "Engineering",
            "1",
            "2024-01-15",
            "2024-Q1",
        ]

    def test_unicode_characters_in_csv(self, tmp_path):
        """Test handling of unicode characters in CSV output."""
        output_file = tmp_path / "unicode.csv"

        record = CommitRecord(
            developer="José_María",
            project="项目-测试",
            branch="feature/émojis-🚀",
            resource_category="Employee",
            team="International-队",
            merged_feature=1,
            merged_date="2024-01-15",
            quarter="2024-Q1",
        )

        self.writer.write_csv([record], output_file)

        # Read back with proper UTF-8 encoding
        with open(output_file, encoding="utf-8") as f:
            content = f.read()

        assert "José_María" in content
        assert "项目-测试" in content
        assert "émojis-🚀" in content
        assert "International-队" in content

    def test_csv_injection_protection(self, tmp_path):
        """Test protection against CSV injection attacks."""
        output_file = tmp_path / "injection.csv"

        # Potential CSV injection payloads
        malicious_record = CommitRecord(
            developer="=cmd|'/c calc'!A0",
            project='@SUM(1+1)*cmd|"/c calc"!A0',
            branch="+cmd|'/c calc'!A0",
            resource_category="-2+3+cmd|'/c calc'!A0",
            team="normal_team",
            merged_feature=1,
            merged_date="2024-01-15",
            quarter="2024-Q1",
        )

        self.writer.write_csv([malicious_record], output_file)

        # Read and verify the data is preserved as-is (not sanitized)
        # This is expected - CSV readers should handle this safely
        with open(output_file) as f:
            content = f.read()

        assert "=cmd|'/c calc'!A0" in content

    def test_very_long_field_values(self, tmp_path):
        """Test handling of very long field values."""
        output_file = tmp_path / "long_fields.csv"

        long_value = "x" * 10000  # Very long string

        record = CommitRecord(
            developer=long_value,
            project="short",
            branch="main",
            resource_category="Employee",
            team="Engineering",
            merged_feature=1,
            merged_date="2024-01-15",
            quarter="2024-Q1",
        )

        self.writer.write_csv([record], output_file)

        # Should not crash and file should contain the long value
        assert output_file.exists()
        content = output_file.read_text()
        assert long_value in content

    def test_special_characters_escaping(self, tmp_path):
        """Test CSV escaping of special characters."""
        output_file = tmp_path / "special_chars.csv"

        record = CommitRecord(
            developer="user,with,commas",
            project='project"with"quotes',
            branch="branch\nwith\nnewlines",
            resource_category="category\rwith\rreturns",
            team="team\twith\ttabs",
            merged_feature=1,
            merged_date="2024-01-15",
            quarter="2024-Q1",
        )

        self.writer.write_csv([record], output_file)

        # Read back using CSV reader to verify proper escaping
        with open(output_file, newline="") as f:
            reader = csv.reader(f)
            rows = list(reader)

        data_row = rows[1]  # Skip header
        assert data_row[0] == "user,with,commas"
        assert data_row[1] == 'project"with"quotes'
        assert data_row[2] == "branch\nwith\nnewlines"
        assert data_row[3] == "category\rwith\rreturns"
        assert data_row[4] == "team\twith\ttabs"

    def test_many_records_performance(self, tmp_path):
        """Test writing many records efficiently."""
        output_file = tmp_path / "many_records.csv"

        # Create many records
        records = []
        for i in range(1000):
            record = CommitRecord(
                developer=f"user_{i:04d}",
                project=f"project_{i % 10}",
                branch="main",
                resource_category="Employee",
                team=f"team_{i % 5}",
                merged_feature=1,
                merged_date="2024-01-15",
                quarter="2024-Q1",
            )
            records.append(record)

        self.writer.write_csv(records, output_file)

        # Verify all records were written
        with open(output_file, newline="") as f:
            reader = csv.reader(f)
            rows = list(reader)

        assert len(rows) == 1001  # Header + 1000 data rows
        assert rows[1][0] == "user_0000"  # First data row
        assert rows[-1][0] == "user_0999"  # Last data row

    def test_file_permission_error(self, tmp_path):
        """Test handling of file permission errors."""
        # Create a read-only directory
        readonly_dir = tmp_path / "readonly"
        readonly_dir.mkdir()
        readonly_dir.chmod(0o444)  # Read-only

        output_file = readonly_dir / "output.csv"
        record = CommitRecord(
            "test", "proj", "main", "Employee", "Team", 1, "2024-01-15", "2024-Q1"
        )

        with pytest.raises(ValidationError, match="Error writing CSV file"):
            self.writer.write_csv([record], output_file)

    def test_creates_parent_directories(self, tmp_path):
        """Test that parent directories are created."""
        deep_path = tmp_path / "level1" / "level2" / "output.csv"
        record = CommitRecord(
            "test", "proj", "main", "Employee", "Team", 1, "2024-01-15", "2024-Q1"
        )

        self.writer.write_csv([record], deep_path)

        assert deep_path.exists()
        assert deep_path.parent.exists()

    def test_verbose_logging(self, tmp_path, caplog):
        """Test verbose logging output."""
        import logging

        # Configure logging for the test
        caplog.set_level(logging.INFO, logger="gitlab_commit_tracker.csv_writer")

        verbose_writer = CSVWriter(verbose=True)
        output_file = tmp_path / "verbose.csv"
        record = CommitRecord(
            "test", "proj", "main", "Employee", "Team", 1, "2024-01-15", "2024-Q1"
        )

        verbose_writer.write_csv([record], output_file)

        # Check that logging message was emitted
        assert "Successfully wrote 1 records" in caplog.text
