"""Data transformation utilities."""

from datetime import date

from .models import Commit, CommitRecord, IndividualCommitRecord, MergeRequest, User


class DataTransformer:
    """Transforms merge request and commit data into CSV records."""

    def merge_request_to_record(self, mr: MergeRequest, user: User) -> CommitRecord:
        """Convert merge request and user data to CSV record."""
        merged_date = mr.merged_at.date()
        quarter = self.calculate_quarter(merged_date)

        return CommitRecord(
            developer=mr.author_username,
            project=mr.project_name,
            branch=mr.target_branch,
            resource_category=user.resource_category,
            team=user.team,
            merged_feature=1,  # Always 1 as per spec
            merged_date=merged_date.isoformat(),  # YYYY-MM-DD format
            quarter=quarter,
        )

    def calculate_quarter(self, merged_date: date) -> str:
        """Calculate quarter in YYYY-QN format from date."""
        year = merged_date.year
        month = merged_date.month

        if month <= 3:
            quarter_num = 1
        elif month <= 6:
            quarter_num = 2
        elif month <= 9:
            quarter_num = 3
        else:
            quarter_num = 4

        return f"{year}-Q{quarter_num}"

    def commit_to_record(self, commit: Commit, user: User) -> IndividualCommitRecord:
        """Convert commit and user data to individual commit CSV record."""
        commit_date = commit.committed_at.date()
        quarter = self.calculate_quarter(commit_date)

        # Get day of week and hour
        day_of_week = commit.committed_at.strftime("%A")  # Full day name (Monday, Tuesday, etc.)
        hour_of_day = commit.committed_at.hour  # 0-23

        return IndividualCommitRecord(
            developer=commit.author_username,
            project=commit.project_name,
            branch=commit.branch_name,
            resource_category=user.resource_category,
            team=user.team,
            commit_sha=commit.commit_sha,
            commit_date=commit_date.isoformat(),  # YYYY-MM-DD format
            commit_message=commit.commit_message,
            quarter=quarter,
            day_of_week=day_of_week,
            hour_of_day=hour_of_day,
        )
