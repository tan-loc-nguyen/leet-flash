"""Which language a problem's pack is written in, and which of the user's solutions goes with it.

Every consumer (scaffold, validator, missing-pack list, review session) goes through ``resolve``.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from .languages import DEFAULT_SLUG
from .schemas import Problem, Submission

PER_PROBLEM = "per-problem"
MAIN = "main"


@dataclass(frozen=True)
class Resolved:
    pack_lang: str
    user_solution: Submission | None


def solution_lang(submission: Submission) -> str:
    """Slug of a submission; files from before multi-language support may have none (they were Python)."""
    return submission.lang or DEFAULT_SLUG


def detected_languages(problems: Iterable[Problem]) -> Counter[str]:
    """Language slug -> number of problems with an accepted submission in it."""
    counts: Counter[str] = Counter()
    for p in problems:
        if p.submissions:
            counts.update(p.submissions.keys())
        elif p.latest_submission:
            counts[solution_lang(p.latest_submission)] += 1
    return counts


def fallback_language(problems: Iterable[Problem]) -> str:
    """The user's most-used language (ties: python3 first, then slug order); python3 when nothing is synced."""
    counts = detected_languages(problems)
    return min(counts, key=lambda s: (-counts[s], s != DEFAULT_SLUG, s), default=DEFAULT_SLUG)


def resolve(problem: Problem, settings: dict, fallback_lang: str = DEFAULT_SLUG) -> Resolved:
    latest = problem.latest_submission
    main = settings.get("mainLanguage")
    if settings.get("languageMode") == MAIN and main:
        return Resolved(main, problem.submissions.get(main) or latest)
    return Resolved(solution_lang(latest) if latest else fallback_lang, latest)


def expected_pack_languages(problems: dict[str, Problem], settings: dict) -> dict[str, str]:
    """Problem slug -> language its pack should be written in."""
    fallback = fallback_language(problems.values())
    return {slug: resolve(p, settings, fallback).pack_lang for slug, p in problems.items()}
