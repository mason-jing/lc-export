<div align="center">
  <img src="extension/icon.png" width="128" height="128" alt="LC Export Logo">
  <h1>lc-export</h1>
  <p>Export your entire LeetCode history into a clean CSV and code archive.</p>
  <br>
  <img src="https://api.visitorbadge.io/api/visitors?path=https%3A%2F%2Fgithub.com%2FIamShreshth%2Flc-export&countColor=%23ffa116&style=flat" alt="Views">
</div>

---

I built **lc-export** to solve a specific problem: LeetCode doesn't let you easily export your own data to see your
progress or analyze your weak spots.

If you want to dump your submission history into Claude or ChatGPT to get insights on your coding patterns, you need a
CSV index of your submissions. This tool grabs all of that data and bundles it alongside your actual code files.

You can use it in two ways:

## 1. Chrome Extension (Recommended)

The easiest way. It uses your active browser session so you don't have to deal with auth tokens, and it zips everything
up completely locally in your browser.

**How to install:**

1. Clone this repository (or download it as a ZIP):
   ```bash
   git clone https://github.com/IamShreshth/lc-export.git
   ```
2. Open Google Chrome and go to `chrome://extensions/`.
3. Toggle **Developer mode** on (top-right corner).
4. Click **Load unpacked** and select the `extension/` folder you just downloaded.
5. Click the new extension icon in your toolbar, pick your mode (All vs Accepted), and hit **Export**.

## 2. Python CLI

If you prefer the terminal, there is a Python script that hits LeetCode's REST and GraphQL APIs to download your data.

The Python CLI requires **Python 3.14 or newer** for native template string literals (t-strings).

**How to run:**

```bash
git clone https://github.com/IamShreshth/lc-export.git
cd lc-export
python3 -m pip install ".[browser]"
python3 -m playwright install chromium
python3 run.py
```

Install the browser support and Chromium once. The interactive launcher exports CSV to your Desktop without saving temporary source files.

On the first run, sign in to LeetCode in the opened Chromium window, complete any two-factor verification, then press Enter in the terminal. LC Export verifies your login and reuses the dedicated browser profile on later runs. If the session expires, sign in again. You do not need to find or copy cookies manually.

The profile is stored locally in `~/.lc-export/browser-profile`, separate from your regular browser profile. It contains sensitive browser session data; do not share it or commit it to Git. The program does not read your regular Chrome or Edge profile, request your password in the terminal, or write the session token into a separate file. To switch accounts, sign out in the dedicated browser profile or remove that profile while the exporter browser is closed.

To export both code and CSV using browser authentication, run:

```bash
python3 -m lc_export --auth browser --folder export --csv-output submissions.csv --no-problem-statement
```

The CSV is generated directly from submission metadata. The former standalone `generate_csv.py` file-name parser has been retired; use `--csv-output` during export instead.

Built-in file and statement formats use t-strings. Custom CLI formats still support `$name`, `${name}` and `$$` (a literal dollar sign), for example:

```bash
python3 -m lc_export --auth browser --folder export --submission-filename '${id}.${extension}'
```

**Cookie fallback and headless use:** The core CLI (`python3 -m lc_export`) retains cookie authentication by default, including when running in Docker or piping a cookie over stdin. You can use the interactive launcher without installing Playwright as follows:

```bash
python3 -m pip install -r requirements.txt
python3 run.py --auth cookie
```

The CLI will prompt for the cookie without echoing it in the terminal; you can find `LEETCODE_SESSION` in your browser's Developer Tools under Application > Cookies. Browser mode is intended for a desktop with a visible browser.

---

## ⚠️ Disclaimer

> [!WARNING]
> Do not upload downloaded LeetCode problem descriptions to public repositories. They are the intellectual property of
LeetCode LLC. This tool is built for personal archive and AI-analysis purposes.
