import asyncio
from collections import Counter

import httpx
import pytest

from leetcode_review.config import Credentials
from leetcode_review.leetcode.graphql import CredentialsExpiredError, CredentialsMissingError
from leetcode_review.leetcode.provider import LeetCodeProvider
from leetcode_review.schemas import Note, Problem
from leetcode_review.storage.problems import ProblemStore, parse_slug
from leetcode_review.sync import SyncReport, add_problem, sync_problems
from tests.conftest import make_pack


def run(coro):
    return asyncio.run(coro)


def do_sync(paths, fake, creds, now, provider_kw=None, **kw):
    async def go():
        async with LeetCodeProvider(creds, transport=fake.transport(), **(provider_kw or {})) as prov:
            return await sync_problems(prov, ProblemStore(paths), now=now, **kw)
    return run(go())


def test_import_creates_one_file_per_problem_with_all_languages(paths, fake, creds, now):
    report = do_sync(paths, fake, creds, now)
    assert (report.solved_found, report.new, report.updated, report.unchanged) == (3, 3, 0, 0)
    assert report.languages == Counter({"python3": 2, "cpp": 2}) and report.without_submission == 0
    assert sorted(f.stem for f in paths.problems.glob("*.json")) == ["lonely-cpp", "two-sum", "valid-parentheses"]
    two = ProblemStore(paths).get("two-sum")
    assert two.status == "solved" and two.leetcode_id == "1" and two.difficulty == "Easy"
    assert two.latest_submission.language == "Python3"
    assert "old" in two.latest_submission.code          # newest ACCEPTED python3, not the wrong answer/cpp
    assert two.latest_submission.submission_id == "102"
    assert two.constraints == ["1 <= n <= 10"] and two.problem_statement.startswith("Statement.")
    assert set(two.submissions) == {"cpp", "python3"}
    assert two.submissions["cpp"].code == "// cpp" and two.submissions["cpp"].language == "C++"
    assert two.submissions["python3"] == two.latest_submission
    assert two.latest_submission.submitted_at == two.last_submitted_at is not None
    lonely = ProblemStore(paths).get("lonely-cpp")
    assert lonely.latest_submission.lang == "cpp" and lonely.latest_submission.code == "// only cpp"


def test_sync_is_idempotent_and_does_not_rewrite_unchanged_files(paths, fake, creds, now):
    do_sync(paths, fake, creds, now)
    before = {f.name: f.read_bytes() for f in paths.problems.glob("*.json")}
    again = do_sync(paths, fake, creds, now.replace(hour=15))
    assert (again.new, again.updated, again.unchanged) == (0, 0, 3)
    assert {f.name: f.read_bytes() for f in paths.problems.glob("*.json")} == before
    assert len(list(paths.problems.glob("*.json"))) == 3


def test_incremental_sync_picks_up_new_solve_and_newer_submission(paths, fake, creds, now):
    do_sync(paths, fake, creds, now)
    fake.add_submission("two-sum", 104, "python3", "Accepted", 1700009999, "class Solution:\n    pass  # new")
    fake.add_problem("3sum", 15, "3Sum", subs=[(401, "python3", "Accepted", 1700003000, "# 3sum")])
    report = do_sync(paths, fake, creds, now.replace(day=2))
    assert (report.new, report.updated, report.unchanged) == (1, 1, 2)
    assert "new" in ProblemStore(paths).get("two-sum").latest_submission.code
    assert report.new_slugs == ["3sum"]


def test_sync_converts_unsolved_to_solved_preserving_notes_and_packs(paths, fake, creds, now):
    store = ProblemStore(paths)
    run(_add_offline(paths, "valid-parentheses", now))
    prob = store.get("valid-parentheses")
    assert prob.status == "unsolved"
    prob.notes.append(Note(id="n1", text="remember the stack", created_at="2026-10-01T00:00:00Z"))
    prob.model_extra["customField"] = "keep me"
    store.save(prob)
    make_pack(paths, "valid-parentheses")
    pack_bytes = (paths.review_packs / "valid-parentheses.json").read_bytes()

    report = do_sync(paths, fake, creds, now)
    after = store.get("valid-parentheses")
    assert after.status == "solved" and after.source == "manual"
    assert after.latest_submission.code.endswith("# vp")
    assert after.notes[0].text == "remember the stack" and after.model_extra["customField"] == "keep me"
    assert report.converted_to_solved == ["valid-parentheses"]
    assert (paths.review_packs / "valid-parentheses.json").read_bytes() == pack_bytes


async def _add_offline(paths, slug, now):
    async with LeetCodeProvider(None) as prov:
        return await add_problem(prov, ProblemStore(paths), slug, now=now, offline=True)


def test_add_problem_online_and_existing(paths, fake, now):
    async def go():
        async with LeetCodeProvider(None, transport=fake.transport()) as prov:
            first = await add_problem(prov, ProblemStore(paths), "https://leetcode.com/problems/two-sum/description/", now=now)
            second = await add_problem(prov, ProblemStore(paths), "two-sum", now=now)
            return first, second
    (p1, created1), (p2, created2) = run(go())
    assert created1 and not created2
    assert p1.status == "unsolved" and p1.title == "Two Sum" and p1.problem_statement


def test_parse_slug():
    assert parse_slug("https://leetcode.com/problems/minimum-window-substring/") == "minimum-window-substring"
    assert parse_slug("Minimum-Window-Substring") == "minimum-window-substring"
    with pytest.raises(ValueError):
        parse_slug("not a slug!")


def test_expired_session_raises_clear_error(paths, fake, creds, now):
    fake.signed_in = False
    with pytest.raises(CredentialsExpiredError) as exc:
        do_sync(paths, fake, creds, now)
    assert "appears to have expired" in str(exc.value) and "LEETCODE_SESSION and csrftoken" in str(exc.value)
    fake.signed_in, fake.http_status = True, 403
    with pytest.raises(CredentialsExpiredError):
        do_sync(paths, fake, creds, now)


def test_missing_credentials_error(paths, fake, now):
    with pytest.raises(CredentialsMissingError):
        do_sync(paths, fake, None, now)


def test_secrets_not_in_repr_and_csrf_fetched_when_missing(fake):
    assert "secret" not in repr(Credentials("session-secret", "csrf-secret"))
    seen = {}

    def handler(req: httpx.Request):
        if req.method == "POST":
            seen["csrf"] = req.headers.get("x-csrftoken")
            seen["cookie"] = req.headers.get("cookie")
        return fake.handler(req)

    async def go():
        async with LeetCodeProvider(Credentials("sess"), transport=httpx.MockTransport(handler)) as prov:
            return await prov.validate_credentials()
    assert run(go()) == "tester"
    assert seen["csrf"] == "fetched-token" and "LEETCODE_SESSION=sess" in seen["cookie"]


def test_pagination_of_solved_list(paths, fake, creds, now):
    for i in range(250):
        fake.add_problem(f"p-{i}", 2000 + i, f"P {i}", subs=())
    async def go():
        async with LeetCodeProvider(creds, transport=fake.transport()) as prov:
            return await prov.get_solved_problems()
    assert len(run(go())) == 253


def test_seed_problems_get_real_statement_on_first_sync(paths, fake, creds, now):
    store = ProblemStore(paths)
    run(_add_offline(paths, "two-sum", now))
    seed = store.get("two-sum")
    seed.source, seed.problem_statement, seed.constraints = "seed", "paraphrased seed text", ["seed constraint"]
    store.save(seed)
    do_sync(paths, fake, creds, now)
    real = store.get("two-sum")
    assert real.source == "leetcode" and real.problem_statement.startswith("Statement.")
    assert real.constraints == ["1 <= n <= 10"] and real.status == "solved"


def test_acceptance_rate_drift_does_not_cause_updates_but_real_change_does(paths, fake, creds, now):
    do_sync(paths, fake, creds, now)
    fake.solved[0]["acRate"] = 50.13          # +0.007 drift
    assert do_sync(paths, fake, creds, now).updated == 0
    fake.solved[0]["acRate"] = 53.0
    assert do_sync(paths, fake, creds, now).updated == 1


def test_sync_maintains_solved_list_without_dropping_entries(paths, fake, creds, now):
    from leetcode_review.content.loader import load_lists, save_list
    save_list(paths, "solved", "Solved list", ["legacy-problem"])
    do_sync(paths, fake, creds, now)
    lst = load_lists(paths)["solved"]
    assert lst["name"] == "Solved list"
    assert lst["problems"] == ["legacy-problem", "two-sum", "valid-parentheses", "lonely-cpp"] or \
        set(lst["problems"]) == {"legacy-problem", "two-sum", "valid-parentheses", "lonely-cpp"}
    before = (paths.lists / "solved.json").read_bytes()
    do_sync(paths, fake, creds, now)
    assert (paths.lists / "solved.json").read_bytes() == before


# ------------------------------------------------------------------ several languages


def test_resync_skips_details_for_unchanged_submissions(paths, fake, creds, now):
    do_sync(paths, fake, creds, now)
    assert fake.calls.count("submissionDetails") == 4
    fake.calls.clear()
    do_sync(paths, fake, creds, now.replace(hour=15))
    assert fake.calls.count("submissionDetails") == 0


def test_new_submission_in_one_language_fetches_only_that_one(paths, fake, creds, now):
    do_sync(paths, fake, creds, now)
    fake.calls.clear()
    fake.add_submission("two-sum", 104, "cpp", "Accepted", 1700009999, "// newer cpp")
    report = do_sync(paths, fake, creds, now.replace(day=2))
    assert fake.calls.count("submissionDetails") == 1 and report.updated == 1
    two = ProblemStore(paths).get("two-sum")
    assert two.latest_submission.lang == "cpp" and two.latest_submission.code == "// newer cpp"
    assert "old" in two.submissions["python3"].code


def test_language_beyond_page_cap_is_ignored(paths, fake, creds, now):
    subs = [(500, "cpp", "Accepted", 1600000000, "// ancient")]
    subs += [(600 + i, "python3", "Accepted", 1700000000 + i, f"# {i}") for i in range(25)]
    fake.add_problem("busy", 50, "Busy", subs=subs)
    report = do_sync(paths, fake, creds, now, provider_kw={"max_submission_pages": 1}, only={"busy"})
    assert set(ProblemStore(paths).get("busy").submissions) == {"python3"} and report.errors == []


def test_language_no_longer_returned_keeps_its_stored_solution(paths, fake, creds, now):
    do_sync(paths, fake, creds, now)
    fake.submissions["two-sum"] = [s for s in fake.submissions["two-sum"] if s["lang"] != "cpp"]
    do_sync(paths, fake, creds, now.replace(day=2))
    assert ProblemStore(paths).get("two-sum").submissions["cpp"].code == "// cpp"


def test_old_format_file_resync_reuses_stored_code(paths, fake, creds, now):
    do_sync(paths, fake, creds, now)
    store = ProblemStore(paths)
    raw = store.get("valid-parentheses").to_json()
    raw.pop("submissions")
    raw["latestSubmission"] = {"submissionId": "201", "language": "Python3", "code": "stored"}
    store.save(Problem.model_validate(raw))
    fake.calls.clear()
    do_sync(paths, fake, creds, now.replace(day=2), only={"valid-parentheses"})
    after = store.get("valid-parentheses")
    assert fake.calls.count("submissionDetails") == 0
    assert after.latest_submission.code == "stored" and after.latest_submission.submitted_at


def test_report_format_lists_languages():
    text = SyncReport(languages=Counter({"python3": 2, "cpp": 2, "java": 5}), without_submission=1).format()
    assert "Solved in: Java (5), C++ (2), Python3 (2)" in text
    assert "1 without an accepted submission" in text
    assert "Solved in" not in SyncReport().format()
