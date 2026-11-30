# Multi-language support — design

Date: 2026-11-30 · Status: draft, awaiting approval

## Intent

leet-flash is being published for peers (students, developers, anyone grinding LeetCode) to fork and run
locally with their own coding agent. Today it only understands Python solutions, so anyone who interviews in
Java, C++, Go, … cannot use it. This change makes the **solution language** flexible. The **repo tooling stays
Python** (`uv run python scripts/…`, engine, tests).

Two parts, in order:

1. An easy, automatic way to support a language: one registry entry, with a working fallback for languages
   that have no entry.
2. Ship entries for the common languages.

## Goals

* Sync detects every language a user has accepted submissions in, per problem, and reports the totals
  ("Solved in: Python3 (212), C++ (41), Java (18)").
* The user chooses between two modes:
  * **main**: every pack (canonical code, card snippets) is written in one language;
  * **per-problem**: each problem is reviewed in the language it was solved in (newest accepted submission wins).
* In main mode, the user's own solution is **still shown when it is in another language**, labelled with its
  language ("Your accepted solution (C++)"). (User decision: option (a).)
* Adding a language = adding one entry to `src/leetcode_review/languages.py`; nothing else changes.
* A language with **no entry still works** (shown by its LeetCode slug, no syntax check).
* Existing Python users' data keeps working unchanged, with no migration step.

## Non-goals

* Changing the language of the repo's own scripts.
* Packs that contain several languages at once (data is per user, so a pack is written for one user).
* Auto-generated test harnesses for compiled languages.
* Translating existing packs automatically when the mode changes; regeneration is agent work, it is only *reported*.

## Anti-goals (failure even if it "works")

* A syntax check that **rejects valid LeetCode code** (e.g. Java without its implicit `java.util` imports,
  C++ referencing `TreeNode`). A false error is worse than no check.
* Sync request volume blowing up for users with many languages.
* Any regression for the existing Python-only data set (271 problems/packs).

## Approaches considered (user picked 1)

1. **Python registry module + automatic fallback — chosen.** One `Language` entry per language in
   `languages.py`; unknown slugs get a fallback entry. Typed, testable, one file to edit.
2. Data file (`languages.toml`) — editable without reading Python, but needs a loader and validation for
   little gain; forkers are developers.
3. One class per language with `check()` / `test_harness()` — only pays off for generated harnesses, which are a
   non-goal. Speculative.

## Design

### 1. Language registry — `src/leetcode_review/languages.py` (new)

```python
@dataclass(frozen=True)
class Language:
    slug: str                 # LeetCode's `lang` slug: "python3", "cpp", "golang", ...
    name: str                 # display: "Python3", "C++", "Go"
    fence: str                # markdown code-fence tag: "python", "cpp", "go"
    ext: str | None = None    # file extension for the checker's temp file: ".go"
    check: list[str] | None = None   # parse-only command; "{file}" is replaced by the temp file path
    preamble: str = ""        # prepended before checking only (e.g. "package main\n" for Go)

LANGUAGES: dict[str, Language] = {...}
def get(slug: str) -> Language          # entry, or fallback Language(slug, slug, slug)
def from_label(label: str) -> str | None  # "Python3" -> "python3" (for old data, see Migration)
```

Python is special-cased: checked in-process with `ast.parse` (exactly today's behaviour), no subprocess.

**Shipped entries.** Checkers are used **only where a parse-only tool exists**, because type-checking tools
reject valid LeetCode snippets. This was verified on this machine (2026-11-30): `javac` fails on `HashMap`
without the import LeetCode adds implicitly and on `TreeNode`, which LeetCode defines outside the snippet;
`<bits/stdc++.h>` does not exist on macOS clang; `gofmt -e` fails on a snippet without `package`, but passes with a
`package main` preamble; `node --check` passes.

| Language | slug | fence | checker |
|---|---|---|---|
| Python 3 | `python3` | `python` | `ast.parse` (built-in, always on) |
| Python 2 | `python` | `python` | none (py2 code may not parse under py3) |
| JavaScript | `javascript` | `javascript` | `node --check {file}` |
| Go | `golang` | `go` | `gofmt -e {file}` + preamble `package main\n` |
| Rust | `rust` | `rust` | `rustfmt --check {file}` (parse-only; not installed here, so untested) |
| Java | `java` | `java` | none (see above) |
| C++ | `cpp` | `cpp` | none (see above) |
| TypeScript | `typescript` | `typescript` | none (`tsc` type-checks) |
| C# | `csharp` | `csharp` | none |
| Kotlin | `kotlin` | `kotlin` | none |
| Swift | `swift` | `swift` | none |

This **differs from what I first proposed in chat** (`javac`, `g++ -fsyntax-only`, `tsc --noEmit`). Testing
showed those would reject valid code (the first anti-goal).

**Checker behaviour** (in the validator): no checker → silent. Checker command not on PATH → warning
`syntax not checked: rustfmt not found`. Checker exits non-zero → **error** with the first lines of its output
(it is parse-only, so a failure means a real syntax error).

### 2. Detecting languages — sync

* `Submission` gains `lang: str | None` (LeetCode slug) and `submitted_at: str | None`. `language` (the display
  label) stays.
* `Problem` gains `submissions: dict[str, Submission]`: the **newest accepted submission per language**, keyed by slug.
  `latest_submission` stays as the newest accepted overall (compatibility, and what per-problem mode uses).
* `provider.get_latest_accepted_submission` → `get_accepted_submissions(slug) -> dict[str, AcceptedSubmission]`:
  scan the submission list (bounded by the existing `max_submission_pages`; the early stop on the first `python3`
  goes away), keep the newest accepted per `lang`, then fetch code with one details query per language.
  **To keep request volume flat:** skip the details query when the stored submission for that language
  has the same `submissionId`.
* `normalize.pick_latest_python` → `pick_latest_per_language`; `language_label` → `languages.get(slug).name`.
* `SyncReport`: `with_python` / `python_unavailable` → `languages: Counter[slug]` (problems with an accepted
  submission in each language) and `without_submission`. The summary prints
  `Solved in: Python3 (212), C++ (41), Java (18)`.

### 3. Choosing — settings + script

* `settings.json` (local, gitignored) gains `languageMode: "main" | "per-problem"` and `mainLanguage: <slug>`.
  Code default when unset: `per-problem` (works with no choice made).
* New `scripts/set_language.py`:
  * no args → table of detected languages with counts, plus the current mode;
  * `--main <slug>` → main mode with that language;
  * `--per-problem` → per-problem mode.
  Same style as `set_topic_weight.py`.
* `CLAUDE.md`: after the first import, if `languageMode` is unset and more than one language was detected, the agent
  shows the counts and asks which mode. With a single language it sets main to that language and says so in one line.

### 4. Resolving — one function every consumer uses

```python
def resolve(problem, settings) -> Resolved:
    # Resolved(pack_lang: str, user_solution: Submission | None)
```

* **main**: `pack_lang = mainLanguage`; `user_solution` = the submission in `mainLanguage` if present,
  else the newest accepted in any language (decision (a)).
* **per-problem**: `pack_lang = latest_submission.lang`; `user_solution = latest_submission`.
* No submission at all (unsolved/manual problem): main → `mainLanguage`; per-problem → the user's most-used
  language across all problems (fallback `python3` when nothing is synced yet); `user_solution = None`.
  *(My call, from the builder read-through.)*

### 5. Packs

* `ReviewPack` gains `language: str = "python3"` (default keeps every existing pack valid; `schemaVersion` stays 1).
  `canonicalCode` and card `code` are written in that language.
* `Card` gains optional `codeLanguage` (defaults to the pack's language), for a card that quotes the user's
  solution in another language (main mode, decision (a)).
* `scaffold_review_pack.py` writes `language = resolve(...).pack_lang`.
* Validator: the `ast.parse` check becomes `languages.check(pack.language, code)`. Also warn
  `pack language java ≠ resolved python3; regenerate` when they differ.
* `list_missing_review_packs.py` also lists **packs with a stale language** (separate section / JSON key
  `staleLanguage`), so a mode change surfaces exactly which packs to regenerate.

### 6. Session output (what the agent shows)

* `solutionCode` gains `language` (display name) and `fence`; label becomes
  `"Your accepted solution (C++)"` when it is not the pack language.
* `recallMaterial.pythonSolution` → `userSolution: {language, fence, code}`; hint ladder step
  `python_solution` → `user_solution`.
* `reveal` / `next` include `fence` next to any `code`.
* `_solution_code` uses `resolve(...).user_solution` instead of `latest_submission`; it only shows the user's
  code for complexity questions when it is in the pack language (the complexity must describe the code shown).

### 7. Docs

`CLAUDE.md`, `docs/REVIEW_PACK_GUIDE.md`, `README.md`: "Python" → "your language"; code blocks use `fence`;
pack generation: write `canonicalCode` in the pack language, **run it against the examples if the toolchain is
installed, otherwise say in the report that it is untested**. Add a short "Adding a language" section (one
registry entry plus its test). `docs/ARCHITECTURE.md`: mention `languages.py`. The broader peer-facing rewrite of
README/CLAUDE.md is a separate, later task.

### Migration (existing data, no step required)

* `Problem` loaded with `latestSubmission` but no `submissions`: build `submissions` from it,
  `lang = from_label(language)` ("Python3" → `python3`). The next sync fills it properly.
* Packs without `language` default to `python3`.
* With no settings, mode is `per-problem`, so the existing Python user resolves to `python3` everywhere: no stale packs.

## Testing

Existing 139 tests must keep passing. New tests:

* registry: every entry has slug/name/fence; `get()` fallback for an unknown slug; `from_label` round-trip;
* `pick_latest_per_language` (several languages, several submissions per language, non-accepted ignored);
* provider: details query skipped when `submissionId` is unchanged (via `httpx.MockTransport`);
* `resolve()`: main with/without a main-language submission (decision (a)), per-problem, no submission;
* migration: an old-format problem file loads with `submissions` filled;
* validator: Python syntax error still an error; checker missing → warning; JS/Go real syntax error → error
  (skipped if `node`/`gofmt` absent); stale-language warning;
* session: `userSolution`, `fence`, cross-language label.

## Left to the builder

Exact module layout inside `languages.py`, how the checker temp file is created and cleaned up, the subprocess
timeout (suggest 10 s), and wording of report lines.

## Prerequisite, not part of this design

The `.gitignore` + `.gitkeep` change for `data/` (already discussed, awaiting approval) should land first.
