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
from lc_export.leetcode_rest import (
    BASE_URL,
    LOGIN_URL,
    SUBMISSIONS_API_URL,
    Submission,
)
from lc_export.utils import (
    dict_camelcase_to_snakecase,
    language_to_extension,
    remove_special_characters,
    REQUEST_HEADERS,
)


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
        logging.debug("LeetCode class instantiated")
        self.session = requests.Session()
        self.session.headers.update(REQUEST_HEADERS)
        self.user_logged = False
        self.user_logged_expiration = datetime.datetime.now()

    def _request(
        self,
        method: Callable[..., requests.Response],
        url: str,
        *,
        operation: str,
        retry: bool = False,
        **kwargs: Any,
    ) -> requests.Response:
        """Retry safe, read-only requests on transient failures only."""
        attempts = MAX_ATTEMPTS if retry else 1
        for attempt in range(1, attempts + 1):
            try:
                response = method(url, timeout=REQUEST_TIMEOUT, **kwargs)
            except (requests.Timeout, requests.ConnectionError):
                if attempt == attempts:
                    raise LeetCodeAPIError(
                        f"LeetCode connection failed or timed out while {operation}"
                    ) from None
            except requests.RequestException:
                raise LeetCodeAPIError(f"LeetCode request failed while {operation}") from None
            else:
                status = response.status_code
                logging.debug("LeetCode returned HTTP %s while %s", status, operation)
                if 200 <= status < 300:
                    return response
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
                if status not in RETRYABLE_STATUS_CODES or attempt == attempts:
                    raise LeetCodeAPIError(
                        f"LeetCode API returned an error while {operation} (HTTP {status})"
                    )

            delay = 2 ** (attempt - 1)
            logging.warning("Retrying LeetCode request while %s in %s seconds", operation, delay)
            sleep(delay)

        raise LeetCodeAPIError(f"LeetCode request failed while {operation}")

    def _request_json(
        self,
        method: Callable[..., requests.Response],
        url: str,
        *,
        operation: str,
        retry: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any]:
        response = self._request(method, url, operation=operation, retry=retry, **kwargs)
        try:
            data = response.json()
        except ValueError:
            raise LeetCodeAPIError(f"Invalid LeetCode JSON response while {operation}") from None
        if not isinstance(data, dict):
            raise LeetCodeAPIError(f"Invalid LeetCode response structure while {operation}")
        return data

    def log_in(self, username: str, password: str) -> bool:
        """
        Log in to LeetCode using username and password
        :param username: LeetCode username
        :param password: LeetCode password
        :return: bool, true if login is successful, false otherwise
        """
        self.user_logged = False
        try:
            self._request(self.session.get, LOGIN_URL, operation="loading login page", retry=True)
        except LeetCodeAuthenticationError:
            return False

        csrftoken = self.session.cookies.get("csrftoken")

        headers = {"Origin": BASE_URL, "Referer": LOGIN_URL}
        payload = {
            "csrfmiddlewaretoken": csrftoken,
            "login": username,
            "password": password,
        }

        try:
            response_post = self._request(
                self.session.post, LOGIN_URL,
                operation="logging in", headers=headers, data=payload,
            )  # Never automatically repeat a credential submission.
        except LeetCodeAuthenticationError:
            return False

        if response_post.status_code == 200 and self.is_user_logged():
            logging.info("Login successful")
            return True
        else:
            logging.warning("Login failed (HTTP %s)", response_post.status_code)
            return False

    def set_cookies(self, cookies: str) -> bool:
        """
        Log in to LeetCode using cookies
        :param cookies: string with cookies to set
        :return: bool, true if login is successful, false otherwise
        """
        valid_cookies = True
        cookie_dict = {}

        for cookie in cookies.split(";"):
            if not cookie.strip():
                continue
            cookie_split = [el.strip() for el in cookie.split("=", 1)]
            if len(cookie_split) != 2 or not cookie_split[0]:
                valid_cookies = False
                break
            cookie_dict[cookie_split[0]] = cookie_split[1]

        valid_cookies = (
                valid_cookies
                and bool(cookie_dict.get("LEETCODE_SESSION"))
        )
        if not valid_cookies:
            logging.error(
                "Cookie format not valid. Expected to contain at least: 'LEETCODE_SESSION=value'"
            )
            return False

        return self.set_cookie_values(cookie_dict)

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
        """
        Check if user is logged in LeetCode account
        :return: bool, true if user is logged in, false otherwise
        """
        if self.user_logged and datetime.datetime.now() < self.user_logged_expiration:
            return True
        self.user_logged = False
        if not self.session.cookies.get_dict().get("LEETCODE_SESSION"):
            return False
        try:
            data = self._request_json(
                self.session.get, SUBMISSIONS_API_URL.format(0, 1),
                operation="validating login", retry=True,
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
        """
        Get LeetCode problem statement
        :param slug: problem identifier
        :return: Problem
        """
        response = self._request_json(
            self.session.post, GRAPHQL_URL,
            operation="fetching problem statement", retry=True,
            json=question_detail_json(slug),
        )
        data = response.get("data")
        question = data.get("question") if isinstance(data, dict) else None
        if response.get("errors") or not isinstance(question, dict):
            raise LeetCodeAPIError("Invalid LeetCode GraphQL response while fetching problem statement")
        try:
            return Problem.from_dict(dict_camelcase_to_snakecase(question))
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
            submission["extension"] = language_to_extension(submission["lang"])
            for key, value in submission.items():
                if isinstance(value, str) and key not in {"url", "code"}:
                    submission[key] = remove_special_characters(value)
            return Submission.from_dict(submission)
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError, OSError):
            raise LeetCodeAPIError("Invalid LeetCode submission data") from None

    def get_submissions(self) -> Iterator[Submission]:
        """
        Get submissions for logged user
        :return: Iterator[Submission], LeetCode submission
        """
        if not self.is_user_logged():
            raise LeetCodeAuthenticationError("User is not logged in to LeetCode")

        offset = 0
        while True:
            logging.debug("Exporting submissions from %s to %s", offset, offset + PAGE_SIZE)
            page = self._request_json(
                self.session.get, SUBMISSIONS_API_URL.format(offset, PAGE_SIZE),
                operation="fetching submissions", retry=True,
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
