"""Show or choose the review language (data/state/settings.json → languageMode, mainLanguage).

  set_language.py                  show detected languages with problem counts, and the current mode
  set_language.py --main cpp       write every pack in one language (LeetCode slug: python3, java, cpp, golang, ...)
  set_language.py --per-problem    review each problem in the language you last solved it in (default)

In main mode your own solution is still shown when it is in another language, labelled with that language.
Existing packs are not translated: scripts/list_missing_review_packs.py lists the ones now in a stale language.
"""

import argparse
import json
import sys

from leetcode_review import config as C
from leetcode_review import language_mode as M
from leetcode_review.languages import LANGUAGES, get
from leetcode_review.storage.atomic_write import atomic_write_json
from leetcode_review.storage.problems import ProblemStore

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
group = ap.add_mutually_exclusive_group()
group.add_argument("--main", metavar="SLUG", help="use one language for every pack")
group.add_argument("--per-problem", action="store_true", help="follow the language of each accepted solution")
a = ap.parse_args()
paths = C.Paths.from_env()
detected = M.detected_languages(ProblemStore(paths).load_all().values())

if a.main or a.per_problem:
    if a.main and a.main not in LANGUAGES and a.main not in detected:
        print(f"ERROR: Unknown language '{a.main}'. Use one of: {', '.join(sorted(set(LANGUAGES) | set(detected)))}",
              file=sys.stderr)
        sys.exit(2)
    raw = json.loads(paths.settings.read_text()) if paths.settings.exists() else {}
    raw["languageMode"] = M.MAIN if a.main else M.PER_PROBLEM
    if a.main:
        raw["mainLanguage"] = a.main
    paths.settings.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_json(paths.settings, raw)

if detected:
    print(f"{'slug':14} {'name':14} {'problems':>8}")
    for slug, count in sorted(detected.items(), key=lambda c: (-c[1], c[0])):
        print(f"{slug:14} {get(slug).name:14} {count:8}")
else:
    print("No accepted submissions detected yet (import or sync first).")
settings = C.load_settings(paths)
main = settings["mainLanguage"]
chosen = "" if paths.settings.exists() and "languageMode" in json.loads(paths.settings.read_text()) else " (default)"
if settings["languageMode"] == M.MAIN and main:
    print(f"\nMode: main ({main})")
else:
    print(f"\nMode: per-problem{chosen}")
