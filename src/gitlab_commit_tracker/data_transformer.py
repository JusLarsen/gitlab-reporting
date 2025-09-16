"""Data transformation utilities."""

from datetime import date

from .models import CommitRecord, MergeRequest, User


class DataTransformer:
    """Transforms merge request data into CSV records."""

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
