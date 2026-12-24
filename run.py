#!/usr/bin/env python3
# launcher script
import subprocess
import sys
from getpass import getpass
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    print("=" * 50)
    print("  🚀 LC Export")
    print("=" * 50)
    print("\nPlease enter your LeetCode authentication cookies.\n")

    session_cookie = getpass("LEETCODE_SESSION: ").strip()
    csrf_token = getpass("csrftoken (optional): ").strip()

    if not session_cookie:
        print("Error: LEETCODE_SESSION cookie is required!")
        sys.exit(1)

    if csrf_token:
        cookie_string = f"LEETCODE_SESSION={session_cookie}; csrftoken={csrf_token};"
    else:
        cookie_string = f"LEETCODE_SESSION={session_cookie};"

    print("\nSelect export mode:")
    print("1. Only accepted submissions (default)")
    print("2. All submissions (including failed, wrong answer, etc.)")
    choice = input("Enter choice [1/2]: ").strip()
    only_accepted = choice != "2"

    print("\n📦 Checking dependencies...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements.txt"], check=True)
    except Exception as e:
        print(f"Failed to install dependencies from requirements.txt: {e}")
        sys.exit(1)

    print("\n⬇️  Downloading your LeetCode submissions (this may take a minute)...")

    with TemporaryDirectory(prefix="lc-export-") as export_dir:
        csv_output = Path.home() / "Desktop" / "LeetCode_Submissions.csv"
        cmd = [
            sys.executable, "-m", "lc_export", "--folder", export_dir,
            "--no-problem-statement", "--csv-output", str(csv_output),
        ]
        if only_accepted:
            cmd.append("--only-accepted")

        result = subprocess.run(cmd, input=f"{cookie_string}\n", capture_output=True, text=True)

        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, file=sys.stderr, end="")

        if result.returncode != 0:
            print(f"Export failed (exit code {result.returncode}).", file=sys.stderr)
            sys.exit(result.returncode)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nCancelled by user.")
        sys.exit(0)
