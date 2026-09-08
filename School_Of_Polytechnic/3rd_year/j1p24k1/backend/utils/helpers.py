"""
Utility Helpers
================
Shared utility functions for CSV export, date formatting, etc.
"""

import csv
import io
import logging
from datetime import datetime
from typing import Dict, List

logger = logging.getLogger(__name__)


def export_attendance_csv(records: List[Dict]) -> str:
    """
    Export attendance records to CSV string.

    Args:
        records: List of attendance record dictionaries.

    Returns:
        CSV-formatted string.
    """
    output = io.StringIO()
    fieldnames = [
        "studentId",
        "studentName",
        "subjectId",
        "date",
        "time",
        "status",
        "confidence",
        "sessionId",
    ]

    writer = csv.DictWriter(
        output,
        fieldnames=fieldnames,
        extrasaction="ignore",
    )
    writer.writeheader()

    for record in records:
        writer.writerow(record)

    return output.getvalue()


def format_datetime(dt: datetime) -> str:
    """Format datetime to ISO string."""
    return dt.isoformat()


def parse_date(date_str: str) -> datetime:
    """Parse a date string in YYYY-MM-DD format."""
    return datetime.strptime(date_str, "%Y-%m-%d")


def get_today_str() -> str:
    """Get today's date as YYYY-MM-DD string."""
    return datetime.now().strftime("%Y-%m-%d")
