"""Command-line entry point for exporting LeetCode submissions."""

import argparse
import logging
import sys
from getpass import getpass
from pathlib import Path

from lc_export._version import __version__
from lc_export.browser_auth import BrowserLoginError, authenticate_with_browser
from lc_export.exporter import ExportOptions, NoSubmissionsError, export_submissions
from lc_export.leetcode import LeetCode, LeetCodeAPIError, LeetCodeAuthenticationError
from lc_export.logging_config import configure_logging
from lc_export.utils import FILE_EXTENSIONS


def _parse_languages(value: str) -> list[str] | None:
    if not value:
        return None
    languages = [lang.strip() for lang in value.split(",")]
    for lang in languages:
        if lang not in FILE_EXTENSIONS:
            raise argparse.ArgumentTypeError(f"Invalid language: '{lang}'")
    return languages


def parse_args():
    parser = argparse.ArgumentParser(prog="lc-export", description="Export LeetCode submissions")
    parser.add_argument("--cookies", help="set LeetCode cookies (prefer the hidden interactive prompt)")
    parser.add_argument(
        "--auth", choices=("browser", "cookie"), default="cookie",
        help="authentication method (default: cookie; browser requires Playwright)",
    )
    parser.add_argument("--folder", type=Path, default=Path("."), help="set output folder")
    parser.add_argument("--csv-output", type=Path, help="write a CSV index to the specified file")
    parser.add_argument("--problem-folder-name", help="custom problem folder name format ($name or ${name})")
    parser.add_argument("--no-problem-statement", action="store_true", help="do not save problem statement")
    parser.add_argument("--problem-statement-filename", help="custom problem statement filename format ($name or ${name})")
    parser.add_argument("--problem-statement-content", help="custom problem statement content format ($name or ${name})")
    parser.add_argument("--submission-filename", help="custom submission filename format ($name or ${name})")
    parser.add_argument("--only-accepted", action="store_true", help="save accepted submissions only")
    parser.add_argument("--only-last-submission", action="store_true", help="only save the last submission for each programming language")
    parser.add_argument(
        "--language", type=_parse_languages,
        help="comma-separated programming languages (e.g. python,cpp,java). Supported: " + ", ".join(FILE_EXTENSIONS),
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="enable verbose logging details")
    parser.add_argument("-vv", "--extra-verbose", action="store_true", help="enable more verbose logging details")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")

    args = parser.parse_args()
    if args.auth == "browser" and args.cookies is not None:
        parser.error("--cookies cannot be combined with --auth browser")
    return args


def main():
    args = parse_args()
    configure_logging(verbose=args.verbose, extra_verbose=args.extra_verbose)
    logging.info("lc-export run with arguments: %s", {key: value for key, value in vars(args).items() if key != "cookies"})

    leetcode = LeetCode()
    try:
        if args.auth == "browser":
            authenticated = authenticate_with_browser(leetcode)
        else:
            cookies = args.cookies
            if not cookies:
                cookies = getpass("Insert LeetCode cookies: ") if sys.stdin.isatty() else input()
            authenticated = leetcode.set_cookies(cookies)

        if not authenticated:
            raise LeetCodeAuthenticationError(
                "Browser login could not be verified. Retry after completing sign-in, or use --auth cookie."
                if args.auth == "browser" else "Cookies not valid. Check README.md for more information."
            )

        options = ExportOptions(
            output_folder=args.folder,
            csv_output=args.csv_output.resolve() if args.csv_output is not None else None,
            only_accepted=args.only_accepted,
            only_last_submission=args.only_last_submission,
            languages=args.language,
            include_problem_statement=not args.no_problem_statement,
            problem_folder_name=args.problem_folder_name,
            problem_statement_filename=args.problem_statement_filename,
            problem_statement_content=args.problem_statement_content,
            submission_filename=args.submission_filename,
        )
        print("Exporting LeetCode submissions...")
        count = export_submissions(leetcode, options)
    except (NoSubmissionsError, LeetCodeAPIError, BrowserLoginError) as exc:
        logging.error("%s", exc)
        sys.exit(1)
    if options.csv_output is not None:
        print(f"Exported {count} submissions to {options.csv_output}")


if __name__ == "__main__":
    main()
