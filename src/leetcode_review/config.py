"""Paths, settings, credentials and every tunable SRS/queue constant.

All tunable numbers live here so they can be reviewed in one place. They are
documented in docs/SRS.md.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Paths:
    """All filesystem locations. Tests build one around a tmp directory."""

    root: Path = REPO_ROOT

    @classmethod
    def from_env(cls) -> Paths:
        override = os.environ.get("LEETCODE_REVIEW_ROOT")
        return cls(Path(override).resolve()) if override else cls()

    @property
    def data(self) -> Path:
        return self.root / "data"

    @property
    def problems(self) -> Path:
        return self.data / "problems"

    @property
    def review_packs(self) -> Path:
        return self.data / "review-packs"

    @property
    def custom_cards(self) -> Path:
        return self.review_packs / "custom"

    @property
    def lists(self) -> Path:
        return self.data / "lists"

    @property
    def state_dir(self) -> Path:
        return self.data / "state"

    @property
    def review_state(self) -> Path:
        return self.state_dir / "review-state.json"

    @property
    def card_flags(self) -> Path:
        return self.state_dir / "card-flags.jsonl"

    @property
    def history(self) -> Path:
        return self.state_dir / "review-history.jsonl"

    @property
    def sessions(self) -> Path:
        return self.state_dir / "sessions.json"

    @property
    def settings(self) -> Path:
        return self.state_dir / "settings.json"

    @property
    def credentials(self) -> Path:
        return self.root / ".local" / "leetcode_credentials.json"

    def ensure_dirs(self) -> None:
        for d in (self.problems, self.review_packs, self.custom_cards, self.lists, self.state_dir):
            d.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------- settings

# Interview-likelihood weight per topic (relative scale; only ratios matter). Override in data/state/settings.json
# (`topicWeights`, merged per key) or with scripts/set_topic_weight.py.
DEFAULT_TOPIC_WEIGHTS = {
    "Hashtable / array": 13,
    "Dynamic programming": 12,
    "Heap / top-k": 12,
    "Binary search": 9,
    "Graph DFS/BFS": 8,
    "Two pointers": 7,
    "Tree DFS/BFS": 6,
    "Sorting / intervals": 6,
    "Linked list": 5,
    "Sliding window": 5,
    "Monotonic stack / deque": 5,
    "Backtracking": 4,
    "Topological sort": 4,
    "Plain stack": 4,
    "Greedy": 4,
    "Union-find": 4,
}
# Which review-pack pattern labels (schemas.PATTERN_TAXONOMY) belong to each weighted topic. A problem's topic is the
# row of its pack's *primary* pattern (the first one listed): the technique you need to recognise in the interview.
TOPIC_PATTERNS = {
    "Hashtable / array": ("Array / Hashing", "Prefix Sum", "Matrix"),
    "Dynamic programming": ("Dynamic Programming",),
    "Heap / top-k": ("Heap / Priority Queue",),
    "Binary search": ("Binary Search",),
    "Graph DFS/BFS": ("Graph", "DFS", "BFS"),
    "Two pointers": ("Two Pointers",),
    "Tree DFS/BFS": ("Tree", "BST"),
    "Sorting / intervals": ("Sorting", "Intervals"),
    "Linked list": ("Linked List",),
    "Sliding window": ("Sliding Window",),
    "Monotonic stack / deque": ("Monotonic Stack",),
    "Backtracking": ("Backtracking",),
    "Topological sort": ("Topological Sort",),
    "Plain stack": ("Stack",),
    "Greedy": ("Greedy",),
    "Union-find": ("Union Find",),
}
DRILL_UNSEEN_WEIGHT = 3.0  # drill mode: weight of a problem whose recognition card was never asked
DRILL_FAIL_WEIGHT = 3.0  # drill mode: extra weight at a 100% failure ratio
SHARE_FACTOR_CAP = 6.0  # a topic that is rare in the candidate pool is boosted at most this much

# LeetCode tags per topic: used only (a) as a fallback for problems whose pack lists no pattern and (b) by
# scripts/check_topic_labels.py to cross-check my pattern labels against LeetCode's own tags.
# Rules: DFS/BFS tags count toward "Tree DFS/BFS" if the problem has a tree tag, else "Graph DFS/BFS"; the generic
# row (Array, Hash Table, String, ...) only applies when no technique row matches; several rows -> highest weight.
# Which LeetCode tags (Problem.tags) belong to each weighted topic. The table is a reference for how likely a topic
# is to be asked; a problem's weight is derived from its tags by review/topics.py:
#   * DFS/BFS tags count toward "Tree DFS/BFS" when the problem also has a tree tag, else "Graph DFS/BFS";
#   * the generic row (Array, Hash Table, String, ...) only applies when no technique row matches;
#   * several technique rows -> their mean; no match at all -> the unlisted weight.
GENERIC_TOPIC = "Hashtable / array"
TREE_TAGS = ("Tree", "Binary Tree", "Binary Search Tree", "Lowest Common Ancestor", "Cartesian Tree")
DFS_BFS_TAGS = ("Depth-First Search", "Breadth-First Search", "Bidirectional Search")
TOPIC_TAGS = {
    "Hashtable / array": ("Array", "Hash Table", "String", "Prefix Sum", "Matrix", "Counting", "Hash Function",
                          "Simulation", "String Matching", "Data Stream"),
    "Dynamic programming": ("Dynamic Programming", "Memoization", "Knapsack Problem", "0-1 Knapsack",
                            "Complete Knapsack", "DP on Trees"),
    "Heap / top-k": ("Heap (Priority Queue)", "Quickselect"),
    "Binary search": ("Binary Search",),
    "Graph DFS/BFS": ("Graph Theory", "Shortest Path", "Bipartite Graph", "Graph Coloring", "Directed Acyclic Graph"),
    "Two pointers": ("Two Pointers",),
    "Tree DFS/BFS": TREE_TAGS,
    "Sorting / intervals": ("Sorting", "Merge Sort", "Bucket Sort", "Counting Sort", "Quicksort", "Radix Sort",
                            "Tournament Sort", "Bubble Sort", "Line Sweep"),
    "Linked list": ("Linked List", "Doubly-Linked List", "Floyd's Cycle Finding Algorithm"),
    "Sliding window": ("Sliding Window",),
    "Monotonic stack / deque": ("Monotonic Stack", "Monotonic Queue"),
    "Backtracking": ("Backtracking",),
    "Topological sort": ("Topological Sort",),
    "Plain stack": ("Stack", "Bracket Sequences"),
    "Greedy": ("Greedy",),
    "Union-find": ("Union-Find",),
}
DEFAULT_UNLISTED_TOPIC_WEIGHT = 1.0  # problems with no tag in TOPIC_TAGS (Math, Design, Bit Manipulation, ...)
URGENT_TOPIC_NUDGE = 4.0     # priority points per doubling of the topic factor for overdue/due/recent-failure problems
URGENT_TOPIC_NUDGE_CAP = 6.0  # keeps the nudge inside a bucket: gaps between urgent buckets are >= 15
WEAK_MODE_TOPIC_EXPONENT = 0.5  # "quiz me on my weak problems" is damped: factor ** 0.5

DEFAULT_SETTINGS = {
    "dailyProblemTarget": 10,
    "topicWeights": DEFAULT_TOPIC_WEIGHTS,
    "unlistedTopicWeight": DEFAULT_UNLISTED_TOPIC_WEIGHT,
    "cardsPerProblem": 4,  # 3-5 recommended
    "showStatement": True,  # include the problem statement with the first question of each problem
    "languageMode": "per-problem",  # or "main": every pack in mainLanguage (scripts/set_language.py)
    "mainLanguage": None,  # LeetCode lang slug, used when languageMode is "main"
    "leetcodeRequestDelaySeconds": 0.4,
}


def load_settings(paths: Paths) -> dict:
    settings = dict(DEFAULT_SETTINGS)
    settings["topicWeights"] = dict(DEFAULT_TOPIC_WEIGHTS)
    if paths.settings.exists():
        user = json.loads(paths.settings.read_text())
        settings["topicWeights"].update(user.pop("topicWeights", {}))  # per-key override
        settings.update(user)
    return settings


# --------------------------------------------------------------------------- credentials


@dataclass(frozen=True)
class Credentials:
    leetcode_session: str
    csrf_token: str = ""  # optional: the client fetches one from leetcode.com when empty

    def __repr__(self) -> str:  # never leak secrets into logs/tracebacks
        return "Credentials(leetcode_session='***', csrf_token='***')"


def load_credentials(paths: Paths) -> Credentials | None:
    """Load credentials from .local/leetcode_credentials.json, else env vars."""
    if paths.credentials.exists():
        data = json.loads(paths.credentials.read_text())
        session = data.get("leetcode_session")
        if session:
            return Credentials(session, data.get("csrf_token") or "")
    session = os.environ.get("LEETCODE_SESSION")
    csrf = os.environ.get("LEETCODE_CSRFTOKEN") or os.environ.get("LEETCODE_CSRF_TOKEN") or ""
    if session:
        return Credentials(session, csrf)
    return None


def save_credentials(paths: Paths, creds: Credentials) -> Path:
    paths.credentials.parent.mkdir(parents=True, exist_ok=True)
    paths.credentials.write_text(
        json.dumps({"leetcode_session": creds.leetcode_session, "csrf_token": creds.csrf_token}, indent=2)
        + "\n"
    )
    paths.credentials.chmod(0o600)
    return paths.credentials


# --------------------------------------------------------------------------- SRS tunables

# Mastery level -> days until next review. Level 0 means "again next session".
LEVEL_INTERVAL_DAYS = (0, 1, 3, 7, 14, 30, 60)
MAX_LEVEL = len(LEVEL_INTERVAL_DAYS) - 1
LEVEL_NAMES = (
    "New / Failed",
    "Early Learning",
    "Learning",
    "Developing",
    "Strong",
    "Very Strong",
    "Mastered",
)

RESULT_POINTS = {"failed": 0, "partial": 1, "correct": 2}
MAX_POINTS = 2

# Relative influence of a card's category on the problem score.
CATEGORY_WEIGHTS = {
    "pattern": 1.5,
    "main_insight": 1.5,
    "time_complexity": 1.25,
    "space_complexity": 1.25,
    "invariant": 1.25,
    "data_structure": 1.0,
    "alternative_approach": 1.0,
    "why_not": 1.0,
    "code_reasoning": 1.0,
    "edge_case": 0.9,
    "implementation_detail": 0.75,
}
CORE_CATEGORIES = ("pattern", "main_insight", "time_complexity", "space_complexity", "invariant")
# A failed card in these categories blocks promotion even with a high score.
PROMOTION_BLOCKING_CATEGORIES = ("pattern", "main_insight")

# Problem score thresholds (score is in [0, 1]).
PROMOTE_SCORE = 0.85
HOLD_SCORE = 0.60
DEMOTE_SCORE = 0.35
DROP_MIXED_POOR = 1  # 0.35 <= score < 0.60
DROP_FAILED = 2  # score < 0.35
DROP_FORGOT = 3  # "I don't remember this problem"
HOLD_INTERVAL_FACTOR = 0.75
WEAK_INTERVAL_FACTOR = 0.75
RECENT_ACCURACY_ALPHA = 0.5  # EMA weight of the newest problem score

# Weak-category detection (per problem, per category).
WEAK_WINDOW = 5  # last N results per category are considered
WEAK_MIN_SEEN = 2
WEAK_ACCURACY = 0.5
WEAK_STREAK = 2  # this many consecutive non-correct answers => weak

# --------------------------------------------------------------------------- queue tunables

BUCKET_PRIORITY = {
    "overdue": 100.0,
    "due": 70.0,
    "recent_failure": 55.0,
    "weak": 35.0,
    "new": 25.0,
    "retention": 8.0,
}
URGENT_BUCKETS = ("overdue", "due", "recent_failure")
OVERDUE_DAY_BONUS = 5.0
OVERDUE_DAY_BONUS_CAP = 10
WEAKNESS_BONUS = 10.0  # * (1 - recentAccuracy)
WEAK_CATEGORY_BONUS = 4.0  # per weak category
RECENT_FAILURE_DAYS = 3
WEAK_PROBLEM_ACCURACY = 0.6
RETENTION_MIN_LEVEL = 4
DIVERSITY_SELECT_FACTOR = 0.9  # per already-selected problem with the same primary pattern
DIVERSITY_ORDER_FACTORS = (0.1, 0.4)  # same pattern as previous / as two back
TIE_JITTER = 3.0

# --------------------------------------------------------------------------- card selection tunables

UNSEEN_CARD_BOOST = 1.5
WEAK_CATEGORY_BOOST = 2.5
FAIL_RATIO_BOOST = 1.5
RECENTLY_SEEN_FACTOR = 0.5  # cards seen within the last day
MAX_CARDS_PER_CATEGORY = 2
CORE_CARD_BASE = 1.5
# Card presentation order (recognition -> reasoning -> details).
CATEGORY_ORDER = (
    "pattern",
    "main_insight",
    "data_structure",
    "invariant",
    "alternative_approach",
    "why_not",
    "code_reasoning",
    "implementation_detail",
    "edge_case",
    "time_complexity",
    "space_complexity",
)
INTERVIEW_CATEGORY_BOOST = {
    "pattern": 2.0,
    "main_insight": 2.0,
    "time_complexity": 2.0,
    "space_complexity": 2.0,
    "invariant": 1.5,
    "data_structure": 1.5,
    "alternative_approach": 1.5,
    "why_not": 1.5,
    "implementation_detail": 1.5,
}

# --------------------------------------------------------------------------- topic aliases

TOPIC_ALIASES = {
    "dp": "dynamic programming",
    "bfs": "breadth-first search",
    "dfs": "depth-first search",
    "heap": "heap / priority queue",
    "heaps": "heap / priority queue",
    "priority queue": "heap / priority queue",
    "pq": "heap / priority queue",
    "dsu": "union find",
    "disjoint set": "union find",
    "topo sort": "topological sort",
    "topological": "topological sort",
    "trees": "tree",
    "binary tree": "tree",
    "graphs": "graph",
    "linked lists": "linked list",
    "two pointer": "two pointers",
    "hashing": "array / hashing",
    "hash map": "array / hashing",
    "hash table": "array / hashing",
    "arrays": "array / hashing",
    "array": "array / hashing",
    "strings": "string",
    "bst": "bst",
    "binary search tree": "bst",
    "stacks": "stack",
    "intervals": "intervals",
    "backtrack": "backtracking",
    "bit manipulation": "bit manipulation",
    "bits": "bit manipulation",
    "greedy": "greedy",
}

LEETCODE_BASE_URL = "https://leetcode.com"
