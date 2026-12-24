"""Write a CSV index directly from submission and problem metadata."""

import csv
from collections.abc import Iterable
from pathlib import Path
from tempfile import TemporaryDirectory

from lc_export.leetcode_rest import Submission


CSV_FIELDS = (
    "Question ID", "Title", "Status", "Date", "Language", "Runtime", "Memory", "Code File",
)


def submission_csv_row(
    question_id: int, title: str, submission: Submission, code_filename: str
) -> dict[str, str | int]:
    return {
        "Question ID": question_id,
        "Title": title,
        "Status": submission.status_display,
        "Date": submission.date_formatted,
        "Language": submission.lang,
        "Runtime": submission.runtime,
        "Memory": submission.memory,
        "Code File": code_filename,
    }


def write_submission_csv(output_path: Path, rows: Iterable[dict[str, str | int]]) -> None:
    """Replace the destination only after the complete CSV has been written."""
    with TemporaryDirectory(prefix=".lc-export-", dir=output_path.parent) as temp_dir:
        temp_path = Path(temp_dir) / output_path.name
        with temp_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        temp_path.replace(output_path)
