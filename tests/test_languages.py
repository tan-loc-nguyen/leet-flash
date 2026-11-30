from __future__ import annotations

import shutil
from dataclasses import replace

import pytest

from leetcode_review import languages
from leetcode_review.languages import LANGUAGES, Language, check_syntax, from_label, get
from leetcode_review.schemas import Card, Problem, ReviewPack

from tests.conftest import recog


def test_every_entry_is_complete():
    assert set(LANGUAGES) == {"python3", "python", "javascript", "golang", "rust", "java", "cpp",
                              "typescript", "csharp", "kotlin", "swift"}
    for slug, lang in LANGUAGES.items():
        assert lang.slug == slug
        assert lang.name and lang.fence
        if lang.check:
            assert lang.ext and "{file}" in lang.check


def test_unknown_slug_falls_back():
    assert get("ruby") == Language("ruby", "ruby", "ruby")
    assert get(None).slug == "python3"
    assert get("").slug == "python3"


def test_from_label():
    assert from_label("Python3") == "python3"
    assert from_label("C++") == "cpp"
    assert from_label("golang") == "golang"
    assert from_label("Klingon") is None


def test_python_syntax_error_is_error():
    level, msg = check_syntax("python3", "def f(:")
    assert level == "error" and msg.startswith("not valid Python:") and "line 1" in msg
    assert check_syntax("python3", "class Solution:\n    pass\n") is None


def test_no_checker_is_silent():
    assert check_syntax("java", "class {{{") is None
    assert check_syntax("ruby", "def (") is None


def test_missing_tool_is_warning(monkeypatch):
    monkeypatch.setattr(languages.shutil, "which", lambda _: None)
    assert check_syntax("javascript", "x") == ("warning", "syntax not checked: node not found")


def test_timeout_is_warning(monkeypatch):
    monkeypatch.setitem(LANGUAGES, "javascript", replace(LANGUAGES["javascript"], check=("sleep", "5")))
    level, msg = check_syntax("javascript", "x", timeout=0.2)
    assert level == "warning" and msg.startswith("syntax not checked:")


def test_checker_crash_is_warning(monkeypatch):
    def boom(*a, **k):
        raise OSError("exec format error")

    monkeypatch.setattr(languages.shutil, "which", lambda _: "/bin/node")
    monkeypatch.setattr(languages.subprocess, "run", boom)
    level, msg = check_syntax("javascript", "x")
    assert level == "warning" and msg.startswith("syntax not checked:")


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_real_js_errors():
    assert check_syntax("javascript", "var twoSum = function(nums) { return []; };") is None
    level, msg = check_syntax("javascript", "var = ;")
    assert level == "error" and msg.startswith("JavaScript syntax error:")


@pytest.mark.skipif(shutil.which("gofmt") is None, reason="gofmt not installed")
def test_real_go_errors():
    assert check_syntax("golang", "func twoSum(nums []int, target int) []int {\n\treturn nil\n}\n") is None
    assert check_syntax("golang", "func twoSum( {")[0] == "error"


# ------------------------------------------------------------------ schema migration


def _old_problem(label: str) -> dict:
    return {"title": "A", "slug": "a", "url": "https://leetcode.com/problems/a/",
            "latestSubmission": {"submissionId": "1", "language": label, "code": "x"}}


def test_old_problem_file_migrates():
    prob = Problem.model_validate(_old_problem("Python3"))
    assert prob.latest_submission.lang == "python3"
    assert prob.submissions["python3"].code == "x"
    assert Problem.model_validate(prob.to_json()).submissions == prob.submissions


def test_unknown_label_keeps_lang_none():
    prob = Problem.model_validate(_old_problem("Klingon"))
    assert prob.latest_submission.lang is None
    assert prob.submissions == {}


def test_pack_defaults_to_python3():
    pack = ReviewPack(problem_slug="a")
    assert pack.language == "python3"
    assert ReviewPack.model_validate(pack.to_json()).to_json()["language"] == "python3"
    assert "codeLanguage" not in recog_card().to_json()


def recog_card() -> Card:
    return Card.model_validate({**recog("recog-a"), "codeLanguage": None})
