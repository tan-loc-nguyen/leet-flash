# leet-flash

Spaced-repetition interview practice for the LeetCode problems you've already solved.

You solved it three weeks ago. Could you explain it today? There's no app: your coding agent, [Claude Code](https://claude.com/claude-code) or [Codex](https://developers.openai.com/codex), asks you short questions, records your answers and brings each problem back for review.

```text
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

*An illustrative session.*

- **Pattern first.** Each problem opens by asking which technique fits and what gives it away. No options, no hints.
- **Recall, not re-solving.** Then come short questions on things like the key insight, complexity, edge cases and your own code.
- **Scheduled for you.** Reviews are spaced from your results, and weak spots come back sooner.
- **Your language.** Review each problem in the language you solved it in, or pick one for everything.

## Quick start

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

Codex blocks network access by default, so approve the commands that import and sync when it asks.

A review pack holds one problem's questions, and only problems with a pack can be reviewed. Later, try `Quiz me on my weak problems`, `Drill my patterns`, `Interview mode: 8 Medium problems` or `What am I weakest at?`

## Languages

By default, each problem uses the language of your newest accepted solution. To use one language for everything, say `Switch to Java`. Existing packs aren't translated, but the agent can regenerate them. Any LeetCode language works. Syntax checks on reference solutions are limited to Python 3, JavaScript, Go and Rust (the last three need their tools installed).

## Your data

Your problems, solutions, notes and history live in `data/`. Your cookie lives in `.local/`.

> [!IMPORTANT]
> Git ignores both, so **nothing backs them up for you.** Copy `data/` somewhere safe. If you version it instead, change `.gitignore` and push only to a private repository. Never commit `.local/`.

Import and sync send your cookie to LeetCode. Anything the agent reads, including your code and answers, goes to its model provider.

## Cost and limits

leet-flash is free and its scripts call no AI service, but your agent needs its own plan or API key. Writing packs uses the most, so generate them in batches.

It isn't affiliated with LeetCode. It uses LeetCode's unofficial API, so import and sync can break. Problem statements remain LeetCode's content: keep them for your own study.

## More

- [Agent rules](AGENTS.md): how the agent runs reviews and grades answers
- [Scheduling](docs/SRS.md): levels, intervals and how problems are picked
- [Review packs](docs/REVIEW_PACK_GUIDE.md): the format and what makes a good question
- [Architecture](docs/ARCHITECTURE.md): storage, code and adding a language

To work on the code, run `uv run pytest`.

Made by [Tan Loc Nguyen](https://www.tanlocnguyen.com). [MIT License](LICENSE), which doesn't cover LeetCode's content.
