#!/usr/bin/env python3
import argparse
import logging
import sys
from getpass import getpass
from pathlib import Path

from lc_export.browser_auth import BrowserLoginError, authenticate_with_browser
from lc_export.exporter import ExportOptions, NoSubmissionsError, export_submissions
from lc_export.leetcode import LeetCode, LeetCodeAPIError, LeetCodeAuthenticationError
from lc_export.logging_config import configure_logging


def prompt_cookies() -> str:
    print("\nPlease enter your LeetCode authentication cookies.\n")

    session_cookie = getpass("LEETCODE_SESSION: ").strip()
    csrf_token = getpass("csrftoken (optional): ").strip()

    if not session_cookie:
        print("Error: LEETCODE_SESSION cookie is required!")
        sys.exit(1)

    return f"LEETCODE_SESSION={session_cookie};" + (f" csrftoken={csrf_token};" if csrf_token else "")


def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description="Export LeetCode submissions to CSV")
    parser.add_argument("--auth", choices=("browser", "cookie"), default="browser",
                        help="authentication method (default: browser)")
    args = parser.parse_args(argv)

    print("LC Export")
    cookie_string = prompt_cookies() if args.auth == "cookie" else None

    only_accepted = input(
        "\nSelect export mode:\n"
        "1. Only accepted submissions (default)\n"
        "2. All submissions (including failed, wrong answer, etc.)\n"
        "Enter choice [1/2]: "
    ).strip() != "2"

    configure_logging()

    csv_output = Path.home() / "Desktop" / "LeetCode_Submissions.csv"
    try:
        leetcode = LeetCode()
        authenticated = (authenticate_with_browser(leetcode) if args.auth == "browser"
                         else leetcode.set_cookies(cookie_string))
        if not authenticated:
            raise LeetCodeAuthenticationError(
                "Browser login could not be verified. Retry after completing sign-in, or use --auth cookie."
                if args.auth == "browser" else "Invalid or expired LeetCode cookies."
            )

        print("\nDownloading your LeetCode submissions (this may take a minute)...")
        count = export_submissions(
            leetcode,
            ExportOptions(csv_output=csv_output, only_accepted=only_accepted, include_problem_statement=False),
        )
    except (NoSubmissionsError, LeetCodeAPIError, BrowserLoginError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        logging.debug("Interactive export failed (%s)", type(exc).__name__)
        print(f"Export failed ({type(exc).__name__}). See debug.log for details.", file=sys.stderr)
        sys.exit(1)

    print(f"Exported {count} submissions to {csv_output}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nCancelled by user.")
        sys.exit(0)
