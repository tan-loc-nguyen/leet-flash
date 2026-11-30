<div align="center">

# leet-flash

### Your LeetCode solves, turned into interview recall practice 🧠

[![License: MIT](https://img.shields.io/badge/license-MIT-859900)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![Claude Code](https://img.shields.io/badge/Claude_Code-D97757?logo=claude&logoColor=white)

[Quick start](#-quick-start) · [Features](#-features) · [Languages](#-any-language) · [How it works](#-how-it-works) · [Your data](#-your-data) · [Costs](#-what-you-need-and-what-it-costs) · [Guides](#-guides)

</div>

```text
> Start today's review

  Today's target: 10 · Due: 3 — the 3 due problems first, then 7 new ones.

  Problem 1/10 — Two Sum
  Easy

  Given an array of numbers and a target, return the indices of the two
  numbers that add up to it.  nums = [2,7,11,15], target = 9  →  [0,1]
  Constraints:
    2 <= nums.length <= 10^4
    Only one valid answer exists.

  Question 1/5
  Which technique solves this problem, and what in the statement or
  constraints points to it?

> hash map of the values I've seen: for each number I need to find
  target - x fast

  Correct. You named the technique and the clue: each element needs a
  fast lookup of one specific partner.
  Patterns: Array / Hashing

  Question 2/5
  Why check for the complement before inserting the current number?
  A. So the map stays sorted while you scan
  B. So an element is never paired with itself
  C. So later duplicates overwrite earlier ones
  D. So the map never holds more than one entry

> B

  Correct. If you insert first, 3 can match itself when the target is 6.

  ⋮

  Two Sum: New → L1 Early Learning · next review tomorrow
```

<div align="center">
<sub>An illustrative session. Your agent asks one question at a time and waits for your answer.</sub>
</div>

<br>

You solved it three weeks ago. Could you explain it in an interview today? leet-flash asks you short questions about the problems **you** solved, records every answer, and brings each problem back when you're likely to be forgetting it. There is no web app and no database: your coding agent ([Claude Code](https://claude.com/claude-code)) is the interface, and everything it remembers is plain JSON on your machine.

## ✨ Features

|  |  |
|---|---|
| 🎯 **Recognition first** | Every problem starts with a free-recall question: which technique solves it, and what in the statement points to it? No options, no hints, graded against a per-problem rubric. `drill` mode asks only this. |
| ⚡ **Recall, not re-solving** | Short questions on the core insight, invariants, complexity, edge cases, trade-offs and your own solution. Complexity questions show code, so you derive the answer. |
| 🔁 **Spaced repetition** | Each problem moves through levels 0 to 6, with up to 60 days between reviews. Weak categories bring a problem back sooner. [The exact math](docs/SRS.md) |
| 🌍 **Your language** | Review everything in one language, or each problem in the language you solved it in. [Details](#-any-language) |
| 🧭 **Modes for how you study** | Daily, weak spots, cram a list, interview, filter by topic, or pattern drill. |
| ⚖️ **Topic weights** | Spend reviews on what your interviews are likely to ask. |
| 🚩 **Bad cards get flagged** | An AI writes the cards, so some will be wrong. The agent flags them and changes nothing until you approve. |
| 🔒 **Local data** | Your solutions, history and notes are git-ignored and stay in `data/`. [What leaves your machine](#-your-data) |

## 🚀 Quick start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), git and [Claude Code](https://claude.com/claude-code).

```sh
git clone https://github.com/tan-loc-nguyen/leet-flash.git
cd leet-flash
uv sync                                       # installs Python 3.12+ and the dependencies
uv run python scripts/set_credentials.py      # your LeetCode cookie, with hidden prompts
claude                                        # start your agent here
```

**The cookie:** log in to leetcode.com, open your browser's dev tools → Application (or Storage) → Cookies, and copy `LEETCODE_SESSION`. `csrftoken` is optional. Run the command in your own terminal, so the cookie never enters a chat.

Then talk to your agent:

```text
Import my LeetCode problems.
Generate review packs for 10 problems.
Start today's review.
```

A **review pack** is the set of questions for one problem. Only problems with a pack can be reviewed, so start with a small batch and generate more as you go.

<details>
<summary><b>What happens on the first run</b></summary>

<br>

1. The import saves one file per solved problem: the statement, tags and your newest accepted solution in each language.
2. If you've solved in more than one language, the agent asks how you want to review. See [Any language](#-any-language).
3. The agent reads each problem and your code, then writes its review pack.
4. A validator checks every pack before you review it.

You can also track a problem you haven't solved: say `Add problem <slug or URL>`.

</details>

<details>
<summary><b>Everyday things to say</b></summary>

<br>

```text
Sync LeetCode.                            Start today's review.
Give me 10 problems today.                Quiz me on my weak problems.
Review Dynamic Programming and Graph.     Interview mode: 8 Medium problems.
Drill my patterns.                        Cram my solved list.
What am I weakest at?                     Switch to Java.
Add a note to 3Sum: ...                   Show flagged cards.
I don't remember this problem.            Give me a hint.
```

</details>

> [!IMPORTANT]
> Everything under `data/` is git-ignored, so **git does not back it up.** Copy the folder somewhere safe if you'd mind losing your history.

## 🌍 Any language

Import reads every language you have accepted solutions in. You choose how to review:

| Mode | What you get |
|---|---|
| **Per problem** (default) | Each problem is reviewed in the language of your newest accepted solution. |
| **Main language** | Every pack is written in one language, such as the one you interview in. If you only solved a problem in another language, you can still see your solution, labelled with that language. |

Say `Switch to Java`, or run `uv run python scripts/set_language.py --main java`. Existing packs aren't translated: `list_missing_review_packs.py` lists the ones now in the wrong language, so the agent can regenerate them when you ask.

Python 3, Python 2, Java, C++, JavaScript, TypeScript, Go, C#, Kotlin, Swift and Rust have names built in. Other LeetCode languages work too, shown by their LeetCode slug.

**Syntax checks** on a pack's reference solution cover Python 3, plus JavaScript, Go and Rust when `node`, `gofmt` or `rustfmt` is installed. Other languages aren't checked, and a passing check doesn't mean the code is correct.

<details>
<summary><b>Adding a language</b></summary>

<br>

To give a language a proper name, code fence and optional check, add one entry to `LANGUAGES` in `src/leetcode_review/languages.py`:

```python
Language("ruby", "Ruby", "ruby", ".rb", ("ruby", "-c", "{file}")),
#        slug    name    fence   ext    parse-only command (optional); `preamble=` is added before checking
```

The slug is LeetCode's `lang` value. The checker must be **parse-only**: type checkers (`javac`, `g++`, `tsc`) reject valid LeetCode snippets because of implicit imports and types the judge defines, such as `TreeNode`. A checker that isn't installed only produces a warning. Add the slug to `test_every_entry_is_complete`, then run `uv run pytest tests/test_languages.py`.

</details>

## 🧩 How it works

```mermaid
flowchart LR
    you([You]) <-->|questions and answers| agent[Claude Code]
    agent -->|runs| scripts[Python scripts]
    scripts <--> data[(data/<br/>JSON + JSONL)]
    scripts -->|import and sync<br/>with your cookie| lc[LeetCode]
    agent -->|writes review packs| data
```

The agent writes the questions and judges your typed answers. Scripts do the rest: they build the queue, grade multiple choice, move levels, schedule reviews and keep the history. [`CLAUDE.md`](CLAUDE.md) tells the agent how to behave.

| Layer | Built with |
|---|---|
| Interface | Claude Code, following `CLAUDE.md` |
| Engine | Python 3.12+, Pydantic, httpx |
| Storage | JSON and append-only JSONL files |
| Tests | pytest, against a fake LeetCode (no credentials needed) |

<details>
<summary><b>Scripts</b></summary>

<br>

You rarely need these, because the agent runs them. All run as `uv run python scripts/<name>.py`.

| Script | Purpose |
|---|---|
| `import_leetcode.py` / `sync_leetcode.py` | Import, then update, your solved problems |
| `add_problem.py` / `remove_problem.py` | Track or remove one problem |
| `set_language.py` | Show your languages and choose how to review |
| `list_missing_review_packs.py` | Problems with no pack, and packs in the wrong language |
| `scaffold_review_pack.py` / `validate_review_packs.py` | Start a pack, then check packs |
| `audit_cards.py` / `flag_card.py` | Find and track weak or wrong cards |
| `review.py` | Run a review session |
| `stats.py` / `query_problems.py` | Progress, weak spots and filtering |
| `set_topic_weight.py` / `check_topic_labels.py` | Weight topics and check their labels |
| `add_note.py` / `add_card.py` / `add_list.py` | Your own notes, cards and problem lists |
| `rebuild_state.py` | Rebuild your progress from the history |
| `set_credentials.py` | Store your LeetCode cookie |

</details>

## 🔒 Your data

```text
data/problems/<slug>.json        statement, tags, your solutions, notes
data/review-packs/<slug>.json    generated questions; custom/<slug>.json holds your own cards
data/lists/*.json                "solved" (kept up to date by sync) and lists you add
data/state/                      progress, answer history, sessions, flags, settings
.local/leetcode_credentials.json your cookie
```

- **Git ignores it.** `data/` (apart from empty placeholder files) and `.local/` are in `.gitignore`. A new clone starts empty.
- **What leaves your machine:** import and sync send your cookie to LeetCode. Whatever your agent reads, including problems, your code and your answers, goes to its model provider.
- **Backups are yours to make.** Copy `data/`. If you'd rather version it with git, that's your call: change `.gitignore` and push only to a **private** repository. A GitHub fork of a public repository is public. Never commit `.local/`.
- **LeetCode's content** stays theirs. Problem statements are saved for your own study, so don't publish them.
- **Lost progress?** If the history survives, `rebuild_state.py` rebuilds your progress from it.

## 💸 What you need and what it costs

- **Tools:** uv, git and Claude Code. Python 3.12 or newer, which uv installs for you.
- **Accounts:** a LeetCode account, and a Claude plan or API key for Claude Code.

leet-flash is free, and its scripts call no AI service, so there is no extra API key. Your agent's usage is what counts against your plan or bill. **Writing review packs is the heavy part**, so generate them in batches.

> [!NOTE]
> This project is not affiliated with LeetCode. Import and sync use LeetCode's unofficial API with your own session, so they can break when LeetCode changes. The LeetCode-specific code is in `src/leetcode_review/leetcode/`. If your session expires, the agent asks you for a new cookie.

## 📚 Guides

| Guide | What's in it |
|---|---|
| [How the agent behaves](CLAUDE.md) | Commands, how a session runs and how answers are graded |
| [Spaced repetition](docs/SRS.md) | Scoring, levels, intervals, weak categories and the queue |
| [Writing review packs](docs/REVIEW_PACK_GUIDE.md) | The pack format and what makes a good question |
| [Architecture](docs/ARCHITECTURE.md) | Storage layout, code map and how state is rebuilt |

To work on the code, run `uv run pytest`.

## 👋 Author

Built by **Tan Loc Nguyen** · [tanlocnguyen.com](https://www.tanlocnguyen.com) · [@tan-loc-nguyen](https://github.com/tan-loc-nguyen)

If this helps your interview prep, a ⭐ is appreciated.

## 📄 Licence

The code and docs are released under the [MIT License](LICENSE). It doesn't cover LeetCode's content, such as problem statements.
