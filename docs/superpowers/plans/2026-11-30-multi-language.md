# Multi-language Support Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let leet-flash review solutions in any LeetCode language (main-language or per-problem mode), with a
one-entry language registry and a working fallback for unregistered languages.

**Architecture:** A pure registry (`languages.py`) maps LeetCode `lang` slugs to display name / code fence / optional
parse-only checker. Sync stores the newest accepted submission *per language*. A single `resolve()` function
(`language_mode.py`) decides, from `settings.json`, which language a problem's pack is written in and which of the
user's submissions to show; scaffold, validator, missing-pack listing and the review session all go through it.

**Tech Stack:** Python 3.12, pydantic v2, httpx (MockTransport in tests), pytest, `uv run`.

**Spec:** `docs/superpowers/specs/2026-11-30-multi-language-design.md` (approved 2026-11-30). Read it first.

## Working rules for the implementer (from the user, 2026-11-30)

* This session will be **compacted after planning**: everything needed is in this plan + the spec.
* Make your own deliberate decisions while implementing. **Record every non-trivial decision** (what, why,
  alternatives) in the decision log:
  `/private/tmp/claude-501/-Users-tan-nguyen-Workspace-leet-flash/38b29ae2-2d40-4379-8a35-19409fab7c73/scratchpad/decisions.md`
  (create it on the first decision; one `## Task N — <title>` heading per entry).
* **Stop and ask the user only when it is critical** and cannot be decided alone (e.g. a change that would
  alter or lose the user's existing data, or contradict the spec).
* Work on branch `feat/multi-language` (create it from `main` in Task 0). Commit at the end of each task.
* **Never modify, delete or regenerate anything in the user's real `data/`**. Tests use `tmp_path` fixtures.
  Read-only scripts against real data are fine (`validate_review_packs.py`, `list_missing_review_packs.py`, `stats.py`).
  Never run `sync_leetcode.py` / `import_leetcode.py` (network + credentials).

## Global Constraints

* Repo tooling stays Python; run everything with `uv run python scripts/<name>.py`, tests with `uv run pytest`.
* No new dependencies.
* Default pack language: `"python3"`; default `languageMode` when unset: `"per-problem"`; `schemaVersion` stays `1`.
* Checkers are **parse-only**; a missing tool is a **warning** `syntax not checked: <tool> not found`; a non-zero exit
  is an **error**. Python is checked in-process with `ast.parse` (unchanged behaviour).
* Checker subprocess timeout: 10 s (timeout → warning, never a crash).
* Existing 139 tests must keep passing, except assertions this plan explicitly changes (Task 3).
* Never print/log credentials (CLAUDE.md hard rule).

## Review Focus

1. **Old-format problem files** whose `latestSubmission.language` is a label (`"Python3"`, `"Python"`) or an unknown
   label → load without error; known labels map to slugs, unknown → `lang=None`, and `resolve()` treats `None` as
   `python3`. (Test in Task 2 and Task 4.)
2. **Typo'd main language** (`set_language.py --main c++`) → rejected with the list of registered + detected slugs,
   settings untouched. (Test in Task 4.)
3. **Checker hangs or crashes** (timeout, OSError) → warning, validator continues. (Test in Task 1 with an injected
   slow command.)
4. **Submissions beyond `max_submission_pages`** → languages found so far are kept, no error. (Test in Task 3.)
5. **Submissions with missing timestamps** → `pick_latest_per_language` stays deterministic (`None` sorts oldest,
   ties broken by higher submission id). (Test in Task 3.)

---

### Task 0: Gitignore user data (prerequisite)

**Files:**
- Modify: `.gitignore`
- Create: `data/problems/.gitkeep`, `data/review-packs/.gitkeep`, `data/lists/.gitkeep`, `data/state/.gitkeep`
- Re-add: `data/review-packs/custom/.gitkeep` (exists on disk, currently untracked)

The user already ran `git rm -r --cached data/problems data/review-packs data/state data/lists` (549 staged deletions;
files are still on disk — **do not touch them**).

- [ ] **Step 1:** `git switch -c feat/multi-language` (staged deletions carry over).
- [ ] **Step 2:** Append to `.gitignore`:
  ```gitignore
  # User data — local only, never committed
  data/**
  !data/*/
  !data/review-packs/custom/
  !data/**/.gitkeep
  ```
- [ ] **Step 3:** Create the four `.gitkeep` files; `git add .gitignore data/problems/.gitkeep data/review-packs/.gitkeep data/lists/.gitkeep data/state/.gitkeep data/review-packs/custom/.gitkeep` (must succeed without `-f`; if it needs `-f`, the ignore rules are wrong).
- [ ] **Step 4: Verify**
  Run: `git check-ignore -q data/problems/two-sum.json && echo ignored; git status --short | grep -v '^D ' `
  Expected: `ignored`; the only non-deletion lines are `M .gitignore` and `A` for the five `.gitkeep` files.
  Also `ls data/problems | wc -l` → `271` (data still on disk).
- [ ] **Step 5: Commit** `git commit -m "chore: keep user data out of git; ship empty data/ skeleton"`

### Task 1: Language registry

**Files:**
- Create: `src/leetcode_review/languages.py`
- Test: `tests/test_languages.py`

**Interfaces — Produces:**
```python
@dataclass(frozen=True)
class Language:
    slug: str; name: str; fence: str
    ext: str | None = None
    check: tuple[str, ...] | None = None   # "{file}" placeholder
    preamble: str = ""
LANGUAGES: dict[str, Language]
def get(slug: str | None) -> Language                 # None/"" -> python3; unknown -> Language(slug, slug, slug)
def from_label(label: str) -> str | None              # case-insensitive match on name or slug; else None
def check_syntax(slug: str, code: str, *, timeout: float = 10.0) -> tuple[str, str] | None
    # None = ok/no checker; ("warning", msg) or ("error", msg)
```
Entries exactly as the spec table (python3, python, javascript, golang, rust, java, cpp, typescript, csharp, kotlin,
swift). `python3`: `check=None` but `check_syntax` special-cases it with `ast.parse` → error
`not valid Python: {msg} (line {lineno})`. `golang`: `check=("gofmt", "-e", "{file}")`, `preamble="package main\n"`,
`ext=".go"`. `javascript`: `("node", "--check", "{file}")`, `.js`. `rust`: `("rustfmt", "--emit", "stdout", "{file}")`,
`.rs`. (Deviation from the spec's `rustfmt --check`: `--check` also exits 1 on mere formatting differences, which would
reject valid code; `--emit stdout` fails only on parse errors. rustfmt is not installed here, so log this as unverified.)

- [ ] **Step 1: Write failing tests** in `tests/test_languages.py`:
  - `test_every_entry_is_complete`: for each `LANGUAGES` value, `slug` == key, `name`/`fence` non-empty, `check` implies `ext`.
  - `test_unknown_slug_falls_back`: `get("ruby") == Language("ruby", "ruby", "ruby")`; `get(None).slug == "python3"`.
  - `test_from_label`: `from_label("Python3") == "python3"`, `from_label("C++") == "cpp"`, `from_label("golang") == "golang"`, `from_label("Klingon") is None`.
  - `test_python_syntax_error_is_error`: `check_syntax("python3", "def f(:")[0] == "error"`; valid code → `None`.
  - `test_no_checker_is_silent`: `check_syntax("java", "class {{{") is None`.
  - `test_missing_tool_is_warning` (monkeypatch `shutil.which` → None): `check_syntax("javascript", "x") == ("warning", "syntax not checked: node not found")`.
  - `test_timeout_is_warning`: monkeypatch `LANGUAGES["javascript"]` to `check=("sleep", "5")`, `timeout=0.2` → result[0] == "warning".
  - `test_real_js_and_go_errors` (`pytest.mark.skipif` tool absent): `check_syntax("javascript", "var = ;")[0] == "error"`; Go func without package passes (`preamble`), broken Go → error.
- [ ] **Step 2:** `uv run pytest tests/test_languages.py -v` → FAIL (module missing).
- [ ] **Step 3:** Implement. Checker writes `preamble + code` to a `tempfile.NamedTemporaryFile(suffix=ext, delete=False)`, runs `subprocess.run(..., capture_output=True, text=True, timeout=timeout)`, deletes the file in `finally`. Error message: `"{name} syntax error: " + first 3 lines of stderr/stdout`. `languages.py` must import nothing from `leetcode_review` (it is imported by `schemas.py`).
- [ ] **Step 4:** `uv run pytest tests/test_languages.py -v` → PASS; `uv run pytest -q` → all pass.
- [ ] **Step 5: Commit** `feat: add language registry with parse-only syntax checks`

### Task 2: Schema changes + migration of old data

**Files:**
- Modify: `src/leetcode_review/schemas.py` (`Submission` ~l.153, `Problem` ~l.164, `PersonalSolution` docstring ~l.200, `Card` ~l.226, `ReviewPack` ~l.299)
- Test: `tests/test_languages.py` (append) or `tests/test_storage.py`

**Interfaces — Produces:**
- `Submission`: + `lang: str | None = None`, + `submitted_at: str | None = None`.
- `Problem`: + `submissions: dict[str, Submission] = {}` (newest accepted per language slug); `latest_submission`
  unchanged in meaning: newest accepted overall.
- `Problem` `model_validator(mode="after")` migration: if `latest_submission` and `latest_submission.lang is None`,
  set `lang = from_label(latest_submission.language)`; if `submissions` is empty and `latest_submission.lang`, set
  `submissions = {lang: latest_submission}`.
- `Card`: + `code_language: str | None = None`.
- `ReviewPack`: + `language: str = "python3"`; update the `canonical_code` comment to "in the pack's language".

- [ ] **Step 1: Failing tests**
  - `test_old_problem_file_migrates`: `Problem.model_validate({..., "latestSubmission": {"submissionId": "1", "language": "Python3", "code": "x"}})` → `.latest_submission.lang == "python3"` and `.submissions["python3"].code == "x"`.
  - `test_unknown_label_keeps_lang_none`: label `"Klingon"` → `lang is None`, `submissions == {}`.
  - `test_pack_defaults_to_python3`: `ReviewPack(problem_slug="a").language == "python3"`; JSON round-trip keeps `"language"`.
- [ ] **Step 2:** run → FAIL.
- [ ] **Step 3:** implement the fields + validator.
- [ ] **Step 4:** `uv run pytest -q` → all pass. Then **real-data check (read-only)**: `uv run python scripts/validate_review_packs.py` → same error/warning count as on `main` (run it on `main` first and note the count in the decision log).
- [ ] **Step 5: Commit** `feat: per-language submissions and pack language in schemas`

### Task 3: Sync detects every language

**Files:**
- Modify: `src/leetcode_review/leetcode/normalize.py:156-167`, `src/leetcode_review/leetcode/provider.py:104-132`, `src/leetcode_review/sync.py:24-50, 60-93, 122-148`
- Test: `tests/test_sync.py`, `tests/test_normalize.py`

**Interfaces:**
- Consumes: `languages.get`, `Submission.lang/submitted_at`, `Problem.submissions` (Tasks 1–2).
- Produces:
  ```python
  def pick_latest_per_language(subs: list[RawSubmission]) -> dict[str, RawSubmission]   # normalize.py
  async def get_accepted_submissions(self, slug: str, known: dict[str, Submission] | None = None
                                     ) -> dict[str, AcceptedSubmission]                    # provider.py
  def merge_problem(existing, summary, details, submissions: dict[str, AcceptedSubmission], now) -> Problem
  SyncReport.languages: Counter[str]   # slug -> problems with an accepted submission in it
  SyncReport.without_submission: int
  ```
  `language_label` and `pick_latest_python` / `get_latest_accepted_submission` are removed (update all callers).
- `get_accepted_submissions`: scan up to `max_submission_pages` (no early stop), pick newest accepted per lang, and for
  each lang **reuse `known[lang]` without a details query when `known[lang].submission_id == best.id`**; otherwise one
  `submissionDetails` query. `Submission(submission_id, language=get(lang).name, lang=lang, code, submitted_at)`.
- `merge_problem`: if `submissions` non-empty: `prob.submissions = {lang: s.submission ...}` merged over existing
  (a language no longer returned keeps its stored entry); `latest_submission` = newest by `submitted_at` (ties: higher
  id); `last_submitted_at` = its timestamp.
- `SyncReport.format()`: replace the two Python lines with
  `Solved in: Python3 (2), C++ (2)` (sorted by count desc, then name) and `{without_submission} without an accepted submission`.

- [ ] **Step 1: Update/add tests**
  - Change `test_import_creates_one_file_per_problem_with_python_solution` → rename `..._with_all_languages`: `report.languages == Counter({"python3": 2, "cpp": 2})`, `report.without_submission == 0`; two-sum `submissions` keys `{"cpp", "python3"}`, `latest_submission.submission_id == "102"` (newest accepted); `lonely-cpp.latest_submission.lang == "cpp"` (was `None` — intended behaviour change).
  - `test_resync_skips_details_for_unchanged_submissions`: sync twice; second run's `fake.calls.count("submissionDetails")` (check the exact recorded op name in `FakeLeetCode.calls`) == 0.
  - `test_new_submission_in_one_language_fetches_only_that_one`: add a newer python3 accepted to two-sum, resync → exactly 1 details call for two-sum.
  - `test_language_beyond_page_cap_is_ignored` (Review Focus 4): provider with `max_submission_pages=1`, 25 python3 subs then 1 old cpp → only `python3`, no error.
  - `test_pick_latest_per_language_none_timestamps` (Review Focus 5, in `test_normalize.py`): two accepted python3 with `timestamp=None`, ids "5" and "7" → picks "7".
  - `test_report_format_lists_languages`: `"Solved in: C++ (2), Python3 (2)"` appears (equal counts → by name).
- [ ] **Step 2:** run → FAIL.
- [ ] **Step 3:** implement; `sync_problems` passes `known=existing.submissions if existing else None`.
- [ ] **Step 4:** `uv run pytest -q` → all pass.
- [ ] **Step 5: Commit** `feat: sync records the newest accepted submission per language`

### Task 4: Language mode, resolve(), set_language.py

**Files:**
- Create: `src/leetcode_review/language_mode.py`, `scripts/set_language.py`
- Modify: `src/leetcode_review/config.py:165-172` (`DEFAULT_SETTINGS` + `"languageMode": "per-problem"`, `"mainLanguage": None`), `docs/SRS.md` only if it lists settings keys
- Test: `tests/test_language_mode.py`, `tests/test_scripts.py`

**Interfaces — Produces:**
```python
@dataclass(frozen=True)
class Resolved:
    pack_lang: str
    user_solution: Submission | None
def detected_languages(problems: Iterable[Problem]) -> Counter[str]   # slug -> problems with a submission
def resolve(problem: Problem, settings: dict, fallback_lang: str = "python3") -> Resolved
```
Rules exactly as spec §4. `fallback_lang` is used for per-problem with no submission; callers pass
`detected_languages(...).most_common(1)[0][0]` or `"python3"`. A submission with `lang None` counts as `python3`.

`scripts/set_language.py` (style of `set_topic_weight.py`, writes `settings.json` via `atomic_write_json`, preserving other keys):
- no args → table `slug  name  problems` from `detected_languages`, then `Mode: per-problem` or `Mode: main (cpp)`;
- `--main <slug>` → validates slug ∈ `LANGUAGES` ∪ detected; else exit 2 with `Unknown language 'c++'. Use one of: …`; on success sets both keys;
- `--per-problem` → sets `languageMode`, leaves `mainLanguage`.

- [ ] **Step 1: Failing tests** (`tests/test_language_mode.py`):
  - `test_main_uses_main_language_submission`, `test_main_falls_back_to_other_language_solution` (decision (a): main `python3`, only cpp submission → `pack_lang == "python3"`, `user_solution.lang == "cpp"`),
  - `test_per_problem_uses_latest`, `test_no_submission_main_and_per_problem` (per-problem → `fallback_lang`),
  - `test_lang_none_counts_as_python3` (Review Focus 1), `test_default_settings_mean_per_problem`.
  - In `tests/test_scripts.py` (follow its existing subprocess/`Paths.from_env` pattern): `test_set_language_rejects_unknown` (Review Focus 2: exit code 2, settings file unchanged), `test_set_language_main_and_table`.
- [ ] **Step 2:** run → FAIL. **Step 3:** implement. **Step 4:** `uv run pytest -q` → pass.
- [ ] **Step 5: Commit** `feat: language mode setting and resolve()`

### Task 5: Packs follow the resolved language

**Files:**
- Modify: `src/leetcode_review/content/scaffold.py:21-33`, `src/leetcode_review/content/validator.py:43, 82-85, 104`, `src/leetcode_review/catalog.py:135-149`, `scripts/list_missing_review_packs.py`, `scripts/scaffold_review_pack.py`, `scripts/validate_review_packs.py` (only if signatures change)
- Test: `tests/test_validation.py`, `tests/test_rebuild_catalog.py`

**Interfaces:**
- Consumes: `resolve`, `detected_languages` (Task 4), `check_syntax` (Task 1).
- Produces:
  - `scaffold_pack(paths, problem, *, force=False, language: str = "python3")` — script passes `resolve(...).pack_lang`.
  - `validate_pack_file(path, known_slugs, *, custom=False, expected_lang: dict[str, str] | None = None)`; `validate_all` builds `expected_lang` (slug → `resolve().pack_lang`) from `ProblemStore` + `load_settings`.
  - Validator: `canonicalCode` checked with `check_syntax(pack.language, ...)`; message keeps the prefix `canonicalCode ` for errors. Warning when `expected_lang[slug] != pack.language`: `pack language {pack} ≠ resolved {expected}; regenerate`.
  - `Catalog.stale_language_packs() -> list[dict]` (`slug, title, packLanguage, expectedLanguage`), only packs with cards.
  - `list_missing_review_packs.py`: text output gets a `Stale language (regenerate):` section; `--json` output becomes `{"missing": [...], "staleLanguage": [...]}` — **this changes the JSON shape**; update the CLAUDE.md pack-generation step accordingly in Task 7 and grep tests/scripts for consumers.
- [ ] **Step 1: Failing tests**: Python error message still contains `canonicalCode is not valid Python`; a `language: "java"` pack with broken Java → no error; per-problem problem with cpp submission + python3 pack → stale warning and listed by `stale_language_packs()`; scaffold writes `"language": "cpp"` when asked.
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** `uv run pytest -q` → pass; real-data read-only: `uv run python scripts/validate_review_packs.py` and `uv run python scripts/list_missing_review_packs.py` → no new errors, no stale packs (user's data is python3 with default per-problem; if any stale appear, it means a non-Python latest submission exists — log it in the decision log, don't change data).
- [ ] **Step 5: Commit** `feat: packs carry a language; validator and missing-pack list check it`

### Task 6: Session output is language-aware

**Files:**
- Modify: `src/leetcode_review/review/session.py:240-262` (`next` card payload), `284-296` (`_solution_code`), `300-310` (`reveal`), `445-460` (`forgot`), `476-490` (`hint`)
- Test: `tests/test_session.py`

**Interfaces — Consumes:** `resolve`, `detected_languages`, `languages.get`. **Produces** (agent-facing JSON, used by Task 7 docs):
- `card` / `reveal` payload: + `"fence": get(card.code_language or pack.language).fence` (always present; harmless when `code` is null).
- `solutionCode`: `{"label", "code", "language": <name>, "fence"}`. Canonical → pack language, label `"Canonical solution"`. User's code is offered for complexity questions **only when `user_solution.lang == pack.language`** (plus the existing `is_optimal` rule); label `"Your accepted solution"`.
- `recallMaterial.pythonSolution` → `"userSolution": {"language", "fence", "code"} | None`; label language even when it differs from the pack (decision (a)).
- hint ladder key `python_solution` → `user_solution` (value stays the code string); when that step is returned, the
  hint result also carries `"language": <name>` and `"fence"`.
- [ ] **Step 1: Failing tests**: complexity question on a pack without `canonicalCode`, main `python3`, only cpp submission → `solutionCode is None`; with python3 submission → label `Your accepted solution`, `fence == "python"`; `forgot` → `userSolution.language == "C++"` in the cpp-only case; hint ladder last step key `user_solution`; update existing tests asserting `pythonSolution` / `python_solution`.
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** `uv run pytest -q` → pass.
- [ ] **Step 5: Commit** `feat: session output names the solution language and code fence`

### Task 7: Docs + agent instructions

**Files:** `CLAUDE.md`, `docs/REVIEW_PACK_GUIDE.md`, `docs/ARCHITECTURE.md`, `README.md`

Scope is **only** what multi-language changes (the peer-facing rewrite is a later, separate task):
- [ ] **Step 1:** `CLAUDE.md`: "Python only (I interview in Python)" → solutions may be any language; tooling is Python. Command table: add `Which language? / Switch to Java` → `set_language.py`. After an import **or sync**, if `languageMode` is unset in `settings.json` and more than one language is detected, show the counts and ask main vs per-problem; with one language run `set_language.py --main <it>` and say so in one line. Every "Python block" → "a code block using the payload's `fence`"; `pythonSolution`/`python_solution` → `userSolution`/`user_solution`; "my previous Python" → "my previous solution". Pack generation: write `canonicalCode` in the pack's `language` (scaffold sets it); run it against the examples if the toolchain is installed, else say "untested" in the batch report; `list_missing_review_packs.py --json` now returns `{missing, staleLanguage}` — regenerate stale ones only after the user says so (they are hand-written content).
- [ ] **Step 2:** `REVIEW_PACK_GUIDE.md`: `language` and `codeLanguage` fields; "clean, runnable Python" → "in the pack's language"; Python-syntax-trivia rule → "language-syntax trivia".
- [ ] **Step 3:** `ARCHITECTURE.md`: code map entries for `languages.py` and `language_mode.py`; `README.md`: replace "Python-only" bullet, add `set_language.py` to the scripts table, and add **"Adding a language"**: one entry in `LANGUAGES` (fields + parse-only rule) and run `uv run pytest tests/test_languages.py`.
- [ ] **Step 4: Verify** `grep -rn -i "python" CLAUDE.md docs/REVIEW_PACK_GUIDE.md README.md` → every remaining hit is about tooling (`uv run python`, `.python-version`, Python 3.12) or the python3 registry entry. `uv run pytest -q` → pass.
- [ ] **Step 5: Commit** `docs: describe multi-language support`

### Final check

- [ ] `uv run pytest -q` → all pass (139 old + new).
- [ ] Read-only on real data: `validate_review_packs.py`, `list_missing_review_packs.py`, `stats.py`, `uv run python scripts/review.py plan` → run without error; counts match `main` (noted in Task 2).
- [ ] Decision log complete; summarize it to the user with the branch name. Do **not** push or open a PR unless asked.
