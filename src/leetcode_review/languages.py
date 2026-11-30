"""Solution languages: one registry entry per LeetCode `lang` slug.

To add a language, add an entry to LANGUAGES. Slugs without an entry still work (shown by slug, no check).
Checkers must be **parse-only**: type checkers reject valid LeetCode snippets (implicit imports, TreeNode).
This module must not import from leetcode_review (schemas.py imports it).
"""
from __future__ import annotations

import ast
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass


@dataclass(frozen=True)
class Language:
    slug: str                             # LeetCode's `lang` slug
    name: str                             # display name
    fence: str                            # markdown code-fence tag
    ext: str | None = None                # temp file extension for the checker
    check: tuple[str, ...] | None = None  # parse-only command; "{file}" is the temp file
    preamble: str = ""                    # prepended before checking only


DEFAULT_SLUG = "python3"

LANGUAGES: dict[str, Language] = {lang.slug: lang for lang in (
    Language("python3", "Python3", "python"),  # checked in-process with ast.parse
    Language("python", "Python", "python"),    # Python 2: may not parse under Python 3, so unchecked
    Language("javascript", "JavaScript", "javascript", ".js", ("node", "--check", "{file}")),
    Language("golang", "Go", "go", ".go", ("gofmt", "-e", "{file}"), "package main\n"),
    # `--emit stdout` fails only on parse errors; `--check` would also fail on formatting differences.
    Language("rust", "Rust", "rust", ".rs", ("rustfmt", "--edition", "2021", "--emit", "stdout", "{file}")),
    Language("java", "Java", "java"),
    Language("cpp", "C++", "cpp"),
    Language("typescript", "TypeScript", "typescript"),
    Language("csharp", "C#", "csharp"),
    Language("kotlin", "Kotlin", "kotlin"),
    Language("swift", "Swift", "swift"),
)}


def get(slug: str | None) -> Language:
    slug = slug or DEFAULT_SLUG
    return LANGUAGES.get(slug) or Language(slug, slug, slug)


def from_label(label: str) -> str | None:
    """Slug for a display label or slug (case-insensitive); None if unknown."""
    wanted = label.strip().lower()
    for lang in LANGUAGES.values():
        if wanted in (lang.slug, lang.name.lower()):
            return lang.slug
    return None


def check_syntax(slug: str, code: str, *, timeout: float = 10.0) -> tuple[str, str] | None:
    """None if the code parses or there is no checker, else ("error" | "warning", message)."""
    lang = get(slug)
    if lang.slug == "python3":
        try:
            ast.parse(code)
        except SyntaxError as e:
            return "error", f"not valid Python: {e.msg} (line {e.lineno})"
        return None
    if not lang.check:
        return None
    tool = lang.check[0]
    if shutil.which(tool) is None:
        return "warning", f"syntax not checked: {tool} not found"

    preamble = lang.preamble
    if preamble.startswith("package ") and re.search(r"^package\s", code, re.MULTILINE):
        preamble = ""  # the code has its own package clause; a second one would be a false error
    with tempfile.NamedTemporaryFile("w", suffix=lang.ext, delete=False, encoding="utf-8") as f:
        f.write(preamble + code)
    try:
        result = subprocess.run([f.name if a == "{file}" else a for a in lang.check],
                                capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "warning", f"syntax not checked: {tool} timed out after {timeout:g}s"
    except (OSError, UnicodeDecodeError) as e:
        return "warning", f"syntax not checked: {tool} failed to run ({e})"
    finally:
        os.unlink(f.name)
    if result.returncode == 0:
        return None
    output = result.stderr.strip() or result.stdout.strip()
    file_name = os.path.basename(f.name)
    summary = " | ".join(output.splitlines()[:3])
    if file_name not in output:  # a parse error names the file; otherwise the tool itself failed (e.g. a broken shim)
        return "warning", f"syntax not checked: {tool} failed: {summary or f'exit code {result.returncode}'}"
    # The tool may print the resolved path (macOS: /private/var/...), so replace the whole path.
    summary = re.sub(rf"[^\s'\"]*{re.escape(file_name)}", f"snippet{lang.ext}", summary)
    return "error", f"{lang.name} syntax error: {summary}"
