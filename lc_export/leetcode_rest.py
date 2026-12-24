from dataclasses import dataclass

from dataclasses_json import dataclass_json

BASE_URL = "https://leetcode.com"
LOGIN_URL = BASE_URL + "/accounts/login/"
SUBMISSIONS_API_URL = BASE_URL + "/api/submissions/?offset={}&limit={}"


@dataclass_json
@dataclass
class Submission:
    id: int
    lang: str
    time: str
    timestamp: int
    status_display: str
    runtime: str
    url: str
    is_pending: str
    title: str
    memory: str
    code: str
    compare_result: str
    title_slug: str
    date_formatted: str
    extension: str
