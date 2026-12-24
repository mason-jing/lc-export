"""
LeetCode Python APIs for retrieving submitted problems and problem statements.
"""

import datetime
import logging
from collections.abc import Callable, Iterator, Mapping
from time import sleep
from typing import Any

import requests

from lc_export.leetcode_graphql import GRAPHQL_URL, question_detail_json, Problem
from lc_export.leetcode_rest import SUBMISSIONS_API_URL, Submission
from lc_export.utils import FILE_EXTENSIONS, REQUEST_HEADERS, remove_special_characters


REQUEST_TIMEOUT = (5, 30)  # Connection timeout, read timeout (seconds).
MAX_ATTEMPTS = 3
RETRYABLE_STATUS_CODES = frozenset({500, 502, 503, 504})
PAGE_SIZE = 20
PAGE_DELAY = 5


class LeetCodeAPIError(RuntimeError):
    """A network or response error with a message safe to log."""


class LeetCodeAuthenticationError(LeetCodeAPIError):
    """LeetCode rejected the current authentication credentials."""


class LeetCode:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(REQUEST_HEADERS)
        self.user_logged = False
        self.user_logged_expiration = datetime.datetime.now()

    def _request_json(
        self,
        method: Callable[..., requests.Response],
        url: str,
        *,
        operation: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Request and validate JSON, retrying transient failures on read-only APIs."""
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = method(url, timeout=REQUEST_TIMEOUT, **kwargs)
            except (requests.Timeout, requests.ConnectionError):
                if attempt == MAX_ATTEMPTS:
                    raise LeetCodeAPIError(
                        f"LeetCode connection failed or timed out while {operation}"
                    ) from None
            except requests.RequestException:
                raise LeetCodeAPIError(f"LeetCode request failed while {operation}") from None
            else:
                status = response.status_code
                logging.debug("LeetCode returned HTTP %s while %s", status, operation)
                if 200 <= status < 300:
                    try:
                        data = response.json()
                    except ValueError:
                        raise LeetCodeAPIError(f"Invalid LeetCode JSON response while {operation}") from None
                    if not isinstance(data, dict):
                        raise LeetCodeAPIError(f"Invalid LeetCode response structure while {operation}")
                    return data
                if status in {401, 403}:
                    self.user_logged = False
                    raise LeetCodeAuthenticationError(
                        f"LeetCode API returned an error while {operation} "
                        f"(HTTP {status}); check authentication"
                    )
                if status == 429:
                    raise LeetCodeAPIError(
                        f"LeetCode rate limit reached while {operation} (HTTP 429); try again later"
                    )
                if status not in RETRYABLE_STATUS_CODES or attempt == MAX_ATTEMPTS:
                    raise LeetCodeAPIError(
                        f"LeetCode API returned an error while {operation} (HTTP {status})"
                    )

            delay = 2 ** (attempt - 1)
            logging.warning("Retrying LeetCode request while %s in %s seconds", operation, delay)
            sleep(delay)

        raise LeetCodeAPIError(f"LeetCode request failed while {operation}")

    def set_cookies(self, cookies: str) -> bool:
        """Parse a cookie header and verify its LeetCode session."""
        cookie_dict = {}
        for cookie in cookies.split(";"):
            if not cookie.strip():
                continue
            key, separator, value = cookie.partition("=")
            if not separator or not key.strip():
                break
            cookie_dict[key.strip()] = value.strip()
        else:
            if cookie_dict.get("LEETCODE_SESSION"):
                return self.set_cookie_values(cookie_dict)

        logging.error("Cookie format not valid. Expected to contain at least: 'LEETCODE_SESSION=value'")
        return False

    def set_cookie_values(self, cookies: Mapping[str, str]) -> bool:
        """Install LeetCode cookies without parsing, logging or exposing their values."""
        if not cookies.get("LEETCODE_SESSION"):
            return False

        self.user_logged = False
        self.session.cookies.clear()
        for cookie_key, cookie_value in cookies.items():
            self.session.cookies.set(
                cookie_key, cookie_value, domain="leetcode.com", path="/", secure=True,
            )
        if self.is_user_logged():
            logging.info("Cookie set successful")
            return True
        return False

    def is_user_logged(self) -> bool:
        """Verify the current session, reusing a recent successful validation."""
        if self.user_logged and datetime.datetime.now() < self.user_logged_expiration:
            return True
        self.user_logged = False
        if not self.session.cookies.get_dict().get("LEETCODE_SESSION"):
            return False
        try:
            data = self._request_json(
                self.session.get, SUBMISSIONS_API_URL.format(0, 1),
                operation="validating login",
            )
        except LeetCodeAuthenticationError:
            return False
        sleep(1)
        if "detail" in data:
            logging.error("User is not logged in or account is invalid!")
            return False
        if not isinstance(data.get("submissions_dump"), list):
            raise LeetCodeAPIError("Invalid LeetCode response while validating login")
        self.user_logged = True
        self.user_logged_expiration = datetime.datetime.now() + datetime.timedelta(hours=5)
        return True

    def get_problem_statement(self, slug: str) -> Problem:
        """Retrieve problem metadata and content."""
        response = self._request_json(
            self.session.post, GRAPHQL_URL,
            operation="fetching problem statement",
            json=question_detail_json(slug),
        )
        data = response.get("data")
        question = data.get("question") if isinstance(data, dict) else None
        if response.get("errors") or not isinstance(question, dict):
            raise LeetCodeAPIError("Invalid LeetCode GraphQL response while fetching problem statement")
        try:
            problem_data = question.copy()
            for api_key, field in (("questionId", "question_id"), ("titleSlug", "title_slug")):
                if api_key in problem_data:
                    problem_data[field] = problem_data.pop(api_key)
            return Problem.from_dict(problem_data)
        except (KeyError, TypeError, ValueError, AttributeError):
            raise LeetCodeAPIError("Invalid LeetCode problem data") from None

    @staticmethod
    def _parse_submission(raw: dict[str, Any]) -> Submission:
        if not isinstance(raw, dict):
            raise LeetCodeAPIError("Invalid LeetCode submission data")
        submission = raw.copy()
        try:
            for key in ("runtime", "memory"):
                submission[key] = submission[key].replace(" ", "")
            submission["date_formatted"] = datetime.datetime.fromtimestamp(
                submission["timestamp"]
            ).strftime("%Y-%m-%d %H.%M.%S")
            submission["extension"] = FILE_EXTENSIONS[submission["lang"]]
            for key, value in submission.items():
                if isinstance(value, str) and key not in {"url", "code"}:
                    submission[key] = remove_special_characters(value)
            return Submission.from_dict(submission)
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError, OSError):
            raise LeetCodeAPIError("Invalid LeetCode submission data") from None

    def get_submissions(self) -> Iterator[Submission]:
        """Yield submissions from each validated API page."""
        if not self.is_user_logged():
            raise LeetCodeAuthenticationError("User is not logged in to LeetCode")

        offset = 0
        while True:
            logging.debug("Exporting submissions from %s to %s", offset, offset + PAGE_SIZE)
            page = self._request_json(
                self.session.get, SUBMISSIONS_API_URL.format(offset, PAGE_SIZE),
                operation="fetching submissions",
            )
            if "detail" in page:
                raise LeetCodeAPIError("LeetCode API returned an error while fetching submissions")
            submissions = page.get("submissions_dump")
            has_next = page.get("has_next")
            if not isinstance(submissions, list) or not isinstance(has_next, bool):
                raise LeetCodeAPIError("Invalid LeetCode submission page structure")
            if has_next and not submissions:
                raise LeetCodeAPIError("LeetCode returned an empty page with more submissions expected")

            for submission in submissions:
                yield self._parse_submission(submission)

            if not has_next:
                break
            offset += PAGE_SIZE
            sleep(PAGE_DELAY)
