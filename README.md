# leet-flash

[![License: MIT](https://img.shields.io/badge/license-MIT-859900)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![Claude Code](https://img.shields.io/badge/Claude_Code-D97757?logo=claude&logoColor=white)
![Codex](https://img.shields.io/badge/Codex-000000)

**Spaced-repetition interview practice for the LeetCode problems you've already solved.**

You solved it three weeks ago. Could you explain it today? There's no app: your coding agent, [Claude Code](https://claude.com/claude-code) or [Codex](https://developers.openai.com/codex), asks you short questions, records your answers and brings each problem back for review.

```console
> Start today's review

  Problem 1/10 — Two Sum · Easy
  Return the indices of the two numbers that add up to the target.
  nums = [2,7,11,15], target = 9  →  [0,1]
  Constraints: 2 <= nums.length <= 10^4, only one valid answer exists

  Question 1/5
  Which technique solves this problem, and what in the statement or
  constraints points to it?

> hash map of the values I've seen, because I need to find target - x fast

  Correct. Each element needs a fast lookup of one specific partner.
  Patterns: Array / Hashing

  ⋮

  Two Sum: New → L1 Early Learning · next review tomorrow
```

<sub>An illustrative session.</sub>

## ✨ Features

|  |  |
|---|---|
| **Pattern first** | Each problem opens by asking which technique fits and what gives it away. No options, no hints. |
| **Recall, not re-solving** | Short questions on the key insight, complexity, edge cases and your own code. |
| **Spaced repetition** | Reviews are scheduled from your results, and weak spots come back sooner. |
| **Study modes** | Daily, weak spots, pattern drill, interview, cram a list or filter by topic. |
| **Your language** | Review each problem in the language you solved it in, or pick one for everything. |

## 🚀 Quick start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), git, and Claude Code or Codex.

```sh
git clone https://github.com/tan-loc-nguyen/leet-flash.git
cd leet-flash
uv sync
uv run python scripts/set_credentials.py   # hidden prompts
claude                                     # or: codex
```

The script asks for your `LEETCODE_SESSION` cookie (`csrftoken` is optional). Find it in your browser's dev tools on leetcode.com, under Application or Storage → Cookies. Run the script in your own terminal, so the cookie never enters a chat.

Then tell the agent:

```text
Import my LeetCode problems.
Generate review packs for 10 problems.
Start today's review.
```

A review pack holds one problem's questions, and only problems with a pack can be reviewed. Codex blocks network access by default, so approve the import and sync commands when it asks.

Later, try `Quiz me on my weak problems`, `Drill my patterns` or `What am I weakest at?`

## 🧩 How it works

```mermaid
flowchart LR
    you([You]) <-->|questions and answers| agent[Claude Code or Codex]
    agent -->|runs| scripts[Python scripts]
    scripts <--> data[(data/<br/>JSON + JSONL)]
    scripts -->|import and sync<br/>with your cookie| lc[LeetCode]
    agent -->|writes review packs| data
```

The agent writes the questions and judges your typed answers. The scripts build the queue, grade multiple choice, schedule reviews and keep your history.

## 🌍 Languages

| Mode | What you get |
|---|---|
| **Per problem** (default) | Each problem uses the language of your newest accepted solution. |
| **Main language** | Every new pack uses one language. Say `Switch to Java`. |

Existing packs aren't translated, but the agent can regenerate them. Any LeetCode language works. Syntax checks on reference solutions are limited to Python 3, JavaScript, Go and Rust (the last three need their tools installed).

## 🔒 Your data

Your problems, solutions, notes and history live in `data/`. Your cookie lives in `.local/`.

> [!IMPORTANT]
> Git ignores both, so **nothing backs them up for you.** Copy `data/` somewhere safe. If you version it instead, change `.gitignore` and push only to a private repository. Never commit `.local/`.

Import and sync send your cookie to LeetCode. Anything the agent reads, including your code and answers, goes to its model provider.

## 💸 Cost and limits

leet-flash is free and its scripts call no AI service, but your agent needs its own plan or API key. Writing packs uses the most, so generate them in batches.

It isn't affiliated with LeetCode. It uses LeetCode's unofficial API, so import and sync can break. Problem statements remain LeetCode's content: keep them for your own study.

## 📚 Docs

| Guide | What's in it |
|---|---|
| [Agent rules](AGENTS.md) | How the agent runs reviews and grades answers |
| [Scheduling](docs/SRS.md) | Levels, intervals and how problems are picked |
| [Review packs](docs/REVIEW_PACK_GUIDE.md) | The format and what makes a good question |
| [Architecture](docs/ARCHITECTURE.md) | Storage, code and adding a language |

To work on the code, run `uv run pytest`.

---

Made by [Tan Loc Nguyen](https://www.tanlocnguyen.com). [MIT License](LICENSE), which doesn't cover LeetCode's content.
