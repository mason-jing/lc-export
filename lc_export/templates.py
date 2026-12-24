"""Native Python 3.14 templates and compatibility with custom export formats."""

from string import Template as LegacyTemplate
from string.templatelib import Template, convert

from lc_export.leetcode_graphql import Problem
from lc_export.leetcode_rest import Submission


def render(template: Template) -> str:
    """Render a t-string with standard conversion and formatting semantics."""
    return "".join(
        part if isinstance(part, str)
        else format(convert(part.value, part.conversion), part.format_spec)
        for part in template
    )


def problem_folder_name(problem: Problem, custom: str | None = None) -> str:
    if custom is not None:
        return LegacyTemplate(custom).substitute(vars(problem))
    return render(t"{problem.question_id}-{problem.title_slug}")


def problem_statement_filename(problem: Problem, custom: str | None = None) -> str:
    if custom is not None:
        return LegacyTemplate(custom).substitute(vars(problem))
    return render(t"{problem.question_id}-{problem.title_slug}.md")


def problem_statement_content(problem: Problem, custom: str | None = None) -> str:
    if custom is not None:
        return LegacyTemplate(custom).substitute(vars(problem))
    return render(
        t"<h1>{problem.question_id} - {problem.title}</h1>"
        t"<h2>Difficulty: {problem.difficulty} - "
        t'<a href="https://leetcode.com/problems/{problem.title_slug}/">'
        t"{problem.title_slug}</a></h2>{problem.content}"
    )


def submission_filename(submission: Submission, custom: str | None = None) -> str:
    if custom is not None:
        return LegacyTemplate(custom).substitute(vars(submission))
    return render(
        t"{submission.date_formatted} - {submission.status_display} - "
        t"runtime {submission.runtime} - memory {submission.memory}.{submission.extension}"
    )
