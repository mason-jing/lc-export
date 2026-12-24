"""
LC Export.

Export your LeetCode submissions and related problem statements.
"""

import argparse
import logging
import sys
from getpass import getpass
from pathlib import Path

from lc_export._version import __version__
from lc_export.browser_auth import BrowserLoginError, authenticate_with_browser
from lc_export.exporter import ExportOptions, NoSubmissionsError, export_submissions
from lc_export.leetcode import LeetCode, LeetCodeAPIError
from lc_export.logging_config import configure_logging
from lc_export.utils import VALID_PROGRAMMING_LANGUAGES


def parse_args():
    parser = argparse.ArgumentParser(
        description="Export LeetCode submissions",
        formatter_class=lambda prog: argparse.RawTextHelpFormatter("lc-export", width=80),
    )

    parser.add_argument(
        "--cookies", type=str,
        help="set LeetCode cookies (prefer the hidden interactive prompt)",
    )
    parser.add_argument(
        "--auth", choices=("browser", "cookie"), default="cookie",
        help="authentication method (default: cookie; browser requires Playwright)",
    )
    parser.add_argument("--folder", type=str, default=".", help="set output folder")
    parser.add_argument(
        "--csv-output", type=Path, help="write a CSV index to the specified file"
    )
    parser.add_argument(
        "--problem-folder-name",
        type=str,
        help="custom problem folder name format ($name or ${name})",
    )
    parser.add_argument(
        "--no-problem-statement",
        dest="no_problem_statement",
        action="store_true",
        help="do not save problem statement",
    )
    parser.add_argument(
        "--problem-statement-filename",
        type=str,
        help="custom problem statement filename format ($name or ${name})",
    )
    parser.add_argument(
        "--problem-statement-content",
        type=str,
        help="custom problem statement content format ($name or ${name})",
    )
    parser.add_argument(
        "--submission-filename",
        type=str,
        help="custom submission filename format ($name or ${name})",
    )
    parser.add_argument(
        "--only-accepted",
        dest="only_accepted",
        action="store_true",
        help="save accepted submissions only",
    )
    parser.add_argument(
        "--only-last-submission",
        dest="only_last_submission",
        action="store_true",
        help="only save the last submission for each programming language",
    )
    parser.add_argument(
        "--language",
        dest="language_unprocessed",
        type=str,
        help="save submissions for specified programming languages.\n"
             "syntax: --language=<lang1>,<lang2>,...\n"
             "languages: python, python3, pythondata, c, cpp,\n"
             "           csharp, java, kotlin, mysql, mssql,\n"
             "           oraclesql, javascript, html, php, golang,\n"
             "           scala, pythonml, rust, ruby, bash, swift,\n"
             "           typescript, elixir, erlang, racket, dart\n"
             "example: --language=python,cpp,java",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        dest="verbose",
        action="store_true",
        help="enable verbose logging details",
    )
    parser.add_argument(
        "-vv",
        "--extra-verbose",
        dest="extra_verbose",
        action="store_true",
        help="enable more verbose logging details",
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version="%(prog)s {version}".format(version=__version__),
    )
    parser.set_defaults(verbose=False, extra_verbose=False)

    args = parser.parse_args()

    if args.auth == "browser" and args.cookies is not None:
        parser.error("--cookies cannot be combined with --auth browser")

    if args.language_unprocessed:
        languages = args.language_unprocessed.split(",")
        args.language = [lang.strip() for lang in languages]
        for lang in languages:
            if lang not in VALID_PROGRAMMING_LANGUAGES:
                parser.error(f"Invalid language: '{lang}'")
        args.language = languages
    else:
        args.language = None

    return args


def main():
    args = parse_args()
    configure_logging(verbose=args.verbose, extra_verbose=args.extra_verbose)

    safe_args = {key: value for key, value in vars(args).items() if key != "cookies"}
    logging.info("lc-export run with arguments: %s", safe_args)

    leetcode = LeetCode()
    try:
        if args.auth == "browser":
            authenticated = authenticate_with_browser(leetcode)
        else:
            cookies = args.cookies
            if not cookies:
                if sys.stdin.isatty():
                    cookies = getpass("Insert LeetCode cookies: ")
                else:
                    cookies = input()
            authenticated = leetcode.set_cookies(cookies)
    except (LeetCodeAPIError, BrowserLoginError) as exc:
        logging.error("%s", exc)
        sys.exit(1)
    if not authenticated:
        if args.auth == "browser":
            logging.error("Browser login could not be verified. Retry after completing sign-in, or use --auth cookie.")
        else:
            logging.error("Cookies not valid. Check README.md for more information.")
        sys.exit(1)

    options = ExportOptions(
        output_folder=Path(args.folder),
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
    try:
        count = export_submissions(leetcode, options)
    except (NoSubmissionsError, LeetCodeAPIError) as exc:
        logging.error("%s", exc)
        sys.exit(1)
    if options.csv_output is not None:
        print(f"Exported {count} submissions to {options.csv_output}")


if __name__ == "__main__":
    main()
