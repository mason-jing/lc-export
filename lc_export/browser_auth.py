"""Opt-in browser authentication using a dedicated, persistent Playwright profile."""

from pathlib import Path
from typing import TYPE_CHECKING

from lc_export.leetcode import LeetCode
from lc_export.leetcode_rest import LOGIN_URL, SUBMISSIONS_API_URL

if TYPE_CHECKING:
    from playwright.sync_api import BrowserContext


class BrowserLoginError(RuntimeError):
    """A browser login error whose message contains no credentials."""


def _load_playwright():
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        raise BrowserLoginError(
            'Browser login requires Playwright. Run python -m pip install ".[browser]" '
            'and python -m playwright install chromium, or use --auth cookie.'
        ) from None
    return sync_playwright, Error


def _try_browser_session(leetcode: LeetCode, context: BrowserContext) -> bool:
    # Ask only for cookies applicable to the LeetCode submission API, not all sites.
    cookies = {
        cookie["name"]: cookie["value"]
        for cookie in context.cookies(SUBMISSIONS_API_URL.format(0, 1))
        if cookie["name"] in {"LEETCODE_SESSION", "csrftoken"}
        and cookie["domain"].lstrip(".").lower() == "leetcode.com"
    }
    if not cookies.get("LEETCODE_SESSION"):
        return False
    return leetcode.set_cookie_values(cookies)


def authenticate_with_browser(leetcode: LeetCode, *, profile_dir: Path | None = None) -> bool:
    """Reuse a browser session, or let the user log in and complete MFA manually."""
    sync_playwright, playwright_error = _load_playwright()
    if profile_dir is None:
        profile_dir = Path.home() / ".lc-export" / "browser-profile"
    try:
        profile_dir.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        profile_dir.mkdir(mode=0o700, exist_ok=True)
    except OSError:
        raise BrowserLoginError("Could not create the dedicated browser profile.") from None

    try:
        with sync_playwright() as playwright:
            context = playwright.chromium.launch_persistent_context(
                user_data_dir=profile_dir, headless=False,
            )
            try:
                if _try_browser_session(leetcode, context):
                    print("Existing LeetCode browser session verified.")
                    return True

                page = context.pages[0] if context.pages else context.new_page()
                page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=30_000)
                print("Log in to LeetCode in the browser, including any two-factor verification.")
                try:
                    input("When you are fully logged in, return here and press Enter: ")
                except EOFError:
                    raise BrowserLoginError("Browser login requires an interactive terminal for the first login.") from None
                return _try_browser_session(leetcode, context)
            finally:
                context.close()
    except playwright_error:
        raise BrowserLoginError(
            "Browser login failed. Make sure Chromium is installed (python -m playwright install chromium), "
            "close any other LC Export browser window, and retry. You can also use --auth cookie."
        ) from None
