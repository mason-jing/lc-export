#!/usr/bin/env python3
# launcher script
import csv
import os
import re
import subprocess
import sys
from getpass import getpass
from pathlib import Path
from tempfile import TemporaryDirectory


def get_desktop_path():
    return str(Path.home() / 'Desktop')


def generate_csv(export_dir, output_csv="LeetCode_Submissions.csv"):
    data = []
    print("Generating CSV...")
    if not os.path.exists(export_dir):
        return False

    for problem_folder in os.listdir(export_dir):
        problem_path = os.path.join(export_dir, problem_folder)
        if not os.path.isdir(problem_path) or problem_folder.startswith('.'):
            continue

        match = re.match(r'^(\d+)\s*-\s*(.*)$', problem_folder)
        if match:
            question_id = match.group(1)
            title = match.group(2)
        else:
            question_id = ""
            title = problem_folder

        for filename in os.listdir(problem_path):
            if filename.endswith(".html") or filename.startswith('.'):
                continue

            sub_match = re.search(r'(.*?) - (.*?) - runtime (.*?) - memory (.*?)\.(.*)', filename)
            if sub_match:
                data.append({
                    "Question ID": question_id,
                    "Title": title,
                    "Status": sub_match.group(2),
                    "Date": sub_match.group(1),
                    "Language": sub_match.group(5),
                    "Runtime": sub_match.group(3),
                    "Memory": sub_match.group(4),
                    "Code File": filename
                })

    if not data:
        print("No submissions found.")
        return False

    keys = ["Question ID", "Title", "Status", "Date", "Language", "Runtime", "Memory", "Code File"]
    desktop_csv = os.path.join(get_desktop_path(), output_csv)

    with open(desktop_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(data)

    print(f"\n✅ Success! Exported {len(data)} submissions.")
    print(f"📂 Your CSV file has been saved to your Desktop as: {output_csv}")
    return True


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
        cmd = [
            sys.executable, "-m", "lc_export", "--folder", export_dir, "--no-problem-statement"
        ]
        if only_accepted:
            cmd.append("--only-accepted")

        result = subprocess.run(cmd, input=f"{cookie_string}\n", capture_output=True, text=True)

        if result.returncode != 0:
            print(f"Export failed (exit code {result.returncode}).", file=sys.stderr)
            if result.stdout:
                print(result.stdout)
            if result.stderr:
                print(result.stderr, file=sys.stderr)
            sys.exit(result.returncode)

        if not generate_csv(export_dir):
            print("Failed to generate CSV: no submission records found.", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nCancelled by user.")
        sys.exit(0)
