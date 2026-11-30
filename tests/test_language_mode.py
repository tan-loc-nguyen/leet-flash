from __future__ import annotations

from collections import Counter

from leetcode_review.config import load_settings
from leetcode_review.language_mode import detected_languages, fallback_language, resolve
from leetcode_review.schemas import Problem, Submission

PER = {"languageMode": "per-problem"}


def main(lang):
    return {"languageMode": "main", "mainLanguage": lang}


def sub(lang, sid="1", label=None):
    return Submission(submission_id=sid, language=label or lang or "Klingon", lang=lang, code=f"// {lang} {sid}")


def prob(*subs, latest=None, slug="a"):
    """`latest` defaults to the last submission given."""
    return Problem(title=slug, slug=slug, url="u", submissions={s.lang: s for s in subs if s.lang},
                   latest_submission=latest or (subs[-1] if subs else None))


def test_main_uses_main_language_submission():
    r = resolve(prob(sub("python3", "1"), sub("cpp", "2")), main("python3"))
    assert (r.pack_lang, r.user_solution.lang) == ("python3", "python3")


def test_main_falls_back_to_other_language_solution():
    r = resolve(prob(sub("cpp")), main("python3"))
    assert (r.pack_lang, r.user_solution.lang) == ("python3", "cpp")


def test_per_problem_uses_latest():
    r = resolve(prob(sub("python3", "1"), sub("cpp", "2")), PER, fallback_lang="java")
    assert (r.pack_lang, r.user_solution.lang) == ("cpp", "cpp")


def test_no_submission_main_and_per_problem():
    assert resolve(prob(), main("rust"), fallback_lang="java") == resolve(prob(), main("rust"))
    assert resolve(prob(), main("rust")).pack_lang == "rust"
    r = resolve(prob(), PER, fallback_lang="java")
    assert (r.pack_lang, r.user_solution) == ("java", None)
    assert resolve(prob(), PER).pack_lang == "python3"


def test_lang_none_counts_as_python3():
    old = prob(sub(None))
    assert resolve(old, PER).pack_lang == "python3"
    assert resolve(old, main("java")).user_solution is old.latest_submission
    assert detected_languages([old]) == Counter({"python3": 1})


def test_main_without_a_main_language_behaves_per_problem():
    assert resolve(prob(sub("cpp")), {"languageMode": "main", "mainLanguage": None}).pack_lang == "cpp"


def test_detected_and_fallback_language():
    problems = [prob(sub("python3"), sub("cpp")), prob(sub("cpp"), slug="b"), prob(slug="c")]
    assert detected_languages(problems) == Counter({"cpp": 2, "python3": 1})
    assert fallback_language(problems) == "cpp"
    assert fallback_language([prob(sub("cpp")), prob(sub("python3"), slug="b")]) == "python3"  # tie
    assert fallback_language([]) == "python3"


def test_default_settings_mean_per_problem(paths):
    settings = load_settings(paths)
    assert settings["languageMode"] == "per-problem" and settings["mainLanguage"] is None
