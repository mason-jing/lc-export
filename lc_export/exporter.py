"""Shared submission export logic for the CLI and interactive launcher."""

import logging
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path
from string import Template

from lc_export.csv_export import submission_csv_row, write_submission_csv
from lc_export.leetcode import LeetCode


DEFAULT_PROBLEM_FOLDER_NAME = "${question_id}-${title_slug}"
DEFAULT_PROBLEM_STATEMENT_FILENAME = "${question_id}-${title_slug}.md"
DEFAULT_PROBLEM_STATEMENT_CONTENT = (
    "<h1>${question_id} - ${title}</h1><h2>Difficulty: ${difficulty} - "
    + '<a href="https://leetcode.com/problems/${title_slug}/">${title_slug}</a></h2>${content}'
)
DEFAULT_SUBMISSION_FILENAME = "${date_formatted} - ${status_display} - runtime ${runtime} - memory ${memory}.${extension}"


@dataclass(frozen=True, slots=True)
class ExportOptions:
    # Without an output folder, export only CSV metadata, not source files.
    output_folder: Path | None = None
    csv_output: Path | None = None
    only_accepted: bool = False
    only_last_submission: bool = False
    languages: Collection[str] | None = None
    include_problem_statement: bool = True
    problem_folder_name: str = DEFAULT_PROBLEM_FOLDER_NAME
    problem_statement_filename: str = DEFAULT_PROBLEM_STATEMENT_FILENAME
    problem_statement_content: str = DEFAULT_PROBLEM_STATEMENT_CONTENT
    submission_filename: str = DEFAULT_SUBMISSION_FILENAME


class NoSubmissionsError(RuntimeError):
    """No submission records matched a requested CSV export."""


def export_submissions(leetcode: LeetCode, options: ExportOptions) -> int:
    """Export matching submissions without changing the process working directory."""
    output_folder = options.output_folder
    if output_folder is None and options.csv_output is None:
        raise ValueError("An output folder or CSV destination is required")
    if output_folder is not None:
        output_folder.mkdir(parents=True, exist_ok=True)

    folder_template = Template(options.problem_folder_name)
    statement_filename_template = Template(options.problem_statement_filename)
    statement_content_template = Template(options.problem_statement_content)
    submission_filename_template = Template(options.submission_filename)

    problem_info: dict[str, tuple[Path | None, int, str]] = {}
    exported_languages: set[tuple[str, str]] = set()
    csv_rows: list[dict[str, str | int]] = []
    last_timestamp: int | None = None
    count = 0

    for submission in leetcode.get_submissions():
        if last_timestamp is not None and submission.timestamp > last_timestamp:
            logging.warning("Submissions are not in reverse chronological order; latest-submission filtering may be inaccurate")
        last_timestamp = submission.timestamp

        if options.only_accepted and submission.status_display != "Accepted":
            logging.info("Skipping %s %s because its status is %s", submission.title_slug, submission.date_formatted, submission.status_display)
            continue
        if options.languages and submission.lang not in options.languages:
            logging.info("Skipping %s %s because its programming language is %s", submission.title_slug, submission.date_formatted, submission.lang)
            continue
        key = (submission.title_slug, submission.lang)
        if options.only_last_submission and key in exported_languages:
            logging.info("Skipping %s %s in %s because a more recent submission has already been exported", submission.title_slug, submission.date_formatted, submission.lang)
            continue
        exported_languages.add(key)

        if submission.title_slug not in problem_info:
            problem = leetcode.get_problem_statement(submission.title_slug)
            problem_folder = None
            if output_folder is not None:
                problem_folder = output_folder / folder_template.substitute(**vars(problem))
                problem_folder.mkdir(parents=True, exist_ok=True)
                if options.include_problem_statement:
                    statement_path = problem_folder / statement_filename_template.substitute(**vars(problem))
                    if not statement_path.exists():
                        statement_path.write_text(statement_content_template.substitute(**vars(problem)), encoding="utf-8")
            problem_info[submission.title_slug] = (problem_folder, problem.question_id, problem.title)

        problem_folder, question_id, title = problem_info[submission.title_slug]
        filename = submission_filename_template.substitute(**vars(submission))
        if problem_folder is not None:
            code_path = problem_folder / filename
            if not code_path.exists():
                logging.info("Writing %s", code_path)
                code_path.write_text(submission.code, encoding="utf-8")
            else:
                logging.info("%s already exists, skipping it", code_path)

        if options.csv_output is not None:
            csv_rows.append(submission_csv_row(question_id, title, submission, filename))
        count += 1

    if options.csv_output is not None:
        if not csv_rows:
            raise NoSubmissionsError("Failed to generate CSV: no submission records found.")
        write_submission_csv(options.csv_output, csv_rows)
    return count
