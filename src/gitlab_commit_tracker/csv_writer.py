"""CSV output functionality."""

import csv
import logging
from pathlib import Path

from .exceptions import ValidationError
from .models import CommitRecord, IndividualCommitRecord


class CSVWriter:
    """Handles CSV file output operations."""

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.logger = logging.getLogger(__name__)

    def write_csv(self, records: list[CommitRecord], output_file: Path) -> None:
        """Write CSV records to file."""
        if not records:
            self.logger.warning("No records to write")
            return

        try:
            # Create parent directory if it doesn't exist
            output_file.parent.mkdir(parents=True, exist_ok=True)

            with open(output_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)

                # Write header
                writer.writerow(
                    [
                        "Developer",
                        "Project",
                        "Branch",
                        "Resource Category",
                        "Team",
                        "MergedFeature",
                        "MergedDate",
                        "Quarter",
                    ]
                )

                # Write data rows
                for record in records:
                    writer.writerow(
                        [
                            record.developer,
                            record.project,
                            record.branch,
                            record.resource_category,
                            record.team,
                            record.merged_feature,
                            record.merged_date,
                            record.quarter,
                        ]
                    )

            if self.verbose:
                self.logger.info(f"Successfully wrote {len(records)} records to {output_file}")

        except Exception as e:
            raise ValidationError(f"Error writing CSV file: {e}")

    def write_commit_csv(self, records: list[IndividualCommitRecord], output_file: Path) -> None:
        """Write individual commit CSV records to file."""
        if not records:
            self.logger.warning("No commit records to write")
            return

        try:
            # Create parent directory if it doesn't exist
            output_file.parent.mkdir(parents=True, exist_ok=True)

            with open(output_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)

                # Write header
                writer.writerow(
                    [
                        "Developer",
                        "Project",
                        "Branch",
                        "Resource Category",
                        "Team",
                        "CommitSHA",
                        "CommitDate",
                        "CommitMessage",
                        "Quarter",
                        "DayOfWeek",
                        "HourOfDay",
                    ]
                )

                # Write data rows
                for record in records:
                    writer.writerow(
                        [
                            record.developer,
                            record.project,
                            record.branch,
                            record.resource_category,
                            record.team,
                            record.commit_sha,
                            record.commit_date,
                            record.commit_message,
                            record.quarter,
                            record.day_of_week,
                            record.hour_of_day,
                        ]
                    )

            if self.verbose:
                self.logger.info(
                    f"Successfully wrote {len(records)} commit records to {output_file}"
                )

        except Exception as e:
            raise ValidationError(f"Error writing commit CSV file: {e}")
