import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "build" / "scripts"))

from tests import _paths  # noqa: E402,F401
from check_docs import check  # noqa: E402
from epic_cleanup import create, open_findings  # noqa: E402

TABLE = "| Task | Title | Depends on | Status | Notes |\n|---|---|---|---|---|\n"


def index(status="done"):
    return (
        "# Task index\n\n## Epic V0 — status: `in_progress`\n\n### M0\n\n" + TABLE
        + "| [T-001](V0/T-001-a.md) | A | — | done | |\n"
        + f"| [T-002](V0/T-002-b.md) | B | T-001 | {status} | |\n"
        + "\n## Later epics\n\nNothing yet.\n"
    )


REVIEW = """# Review T-001

## Round 1 — 2026-01-01 — base abc
### Findings
- F1 [major] lib/a.dart:1 — wrong
- F2 [minor] lib/old.dart:1 — fixed later
### Verdict
VERDICT: CHANGES_REQUESTED

## Round 2 — 2026-01-02 — base abc
### Round 1 findings
- F2 [minor] → fixed. lib/old.dart
### Findings
- F1 [minor] lib/a.dart:3 — raw size, see [UI](../UI_UX.md)
  - use the token
- F2 [minor] docs/plans/T-001.md:9 — plan out of date
### Verdict
VERDICT: APPROVED
"""


class EpicCleanupTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.write("docs/tasks/INDEX.md", index())
        self.write("docs/UI_UX.md", "# UI\n")
        self.write("docs/WORKFLOW.md", "# W\n\n## Definition of Done\n")
        for name in ("T-001-a", "T-002-b"):
            self.write(f"docs/tasks/V0/{name}.md", f"---\nid: {name[:5]}\n---\n")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def read_index(self):
        return (self.root / "docs/tasks/INDEX.md").read_text()

    def test_takes_open_minors_of_the_last_round_and_follow_ups(self):
        self.write("docs/reviews/T-001.md", REVIEW)
        self.write("docs/plans/T-001.md", "## Implementation log\n- Follow-up: lib/z.dart — never closes\n- Deviation: x\n")
        self.assertEqual(open_findings(self.root, "T-001"), [
            "T-001 F1: lib/a.dart:3 — raw size, see UI - use the token",
            "T-001 follow-up: lib/z.dart — never closes",
        ])

    def test_creates_a_valid_task_once(self):
        self.write("docs/reviews/T-001.md", REVIEW)
        self.assertEqual(create(self.root, "V0"), (0, "CREATED T-003 (1 items)"))
        text = self.read_index()
        self.assertLess(text.index("[T-003]"), text.index("## Later epics"))
        self.assertIn("\n\n## Later epics\n\nNothing yet.\n", text)
        self.assertEqual(check(self.root), [])
        self.assertEqual(create(self.root, "V0"), (0, "EXISTS"))
        self.assertEqual(self.read_index(), text)

    def test_splits_many_findings_without_losing_any(self):
        lines = "".join(f"- F{n} [minor] lib/x{n}.dart — item {n}\n" for n in range(1, 61))
        self.write("docs/reviews/T-002.md", f"## Round 1 — d — base x\n### Findings\n{lines}")
        self.assertEqual(create(self.root, "V0"), (0, "CREATED T-003, T-004, T-005 (60 items)"))
        files = sorted((self.root / "docs/tasks/V0").glob("*cleanup*.md"))
        self.assertEqual([f.read_text().count("- [ ] T-002 F") for f in files], [20, 20, 20])
        self.assertEqual(check(self.root), [])

    def test_nothing_open(self):
        before = self.read_index()
        self.assertEqual(create(self.root, "V0"), (0, "NONE"))
        self.assertEqual(self.read_index(), before)

    def test_refuses_an_unfinished_or_unknown_epic(self):
        for status in ("todo", "blocked", "escalated"):
            self.write("docs/tasks/INDEX.md", index(status))
            self.assertEqual(create(self.root, "V0")[0], 1)
        self.assertEqual(create(self.root, "V")[0], 64)


if __name__ == "__main__":
    unittest.main()
