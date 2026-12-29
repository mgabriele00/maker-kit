import json
import tempfile
import unittest
from pathlib import Path

from tests import _paths  # noqa: F401
from check_docs import check

GOOD = {
    "GLOSSARY.md": "# Glossary\n\nSee [rules](docs/DOMAIN_RULES.md) and ADR-0001.\n",
    "docs/DOMAIN_RULES.md": "# Rules\n\n## BR-01 Numbers\n\n- **BR-01.1** Ints.\n- **BR-01.2b** Pairs.\n",
    "docs/adr/0001-x.md": "# ADR-0001\n\nBR-01.1 applies. [up](../../GLOSSARY.md#glossary)\n",
    "docs/tasks/INDEX.md": (
        "# Task index\n\n"
        "| Task | Title | Depends on | Status | Notes |\n|---|---|---|---|---|\n"
        "| [T-001](V0/T-001-a.md) | A | — | done | |\n"
        "| [T-002](V0/T-002-b.md) | B | T-001 | todo | cites BR-01.2b |\n"
    ),
    "docs/tasks/V0/T-001-a.md": "---\nid: T-001\nrules: []\n---\n# T-001\n",
    "docs/tasks/V0/T-002-b.md": "---\nid: T-002\nsize: M\nrules: [BR-01]\n---\n# T-002\n",
    ".github/workflows/ci.yml": "run: echo ${{ secrets.X }} ${{ github.run_number }}\n",
    "docs/CI.md": "```\n[not a link](nowhere.md)\n```\nsee https://example.com and [web](https://x.y)\n",
}


def write(root: Path, files: dict) -> None:
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)


class CheckDocsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        write(self.root, GOOD)

    def tearDown(self):
        self.tmp.cleanup()

    def rules(self):
        return sorted((f.rule, f.detail) for f in check(self.root))

    def test_clean_tree_has_no_findings(self):
        self.assertEqual(check(self.root), [])

    def test_broken_link(self):
        write(self.root, {"README.md": "[x](docs/MISSING.md)\n"})
        self.assertEqual([f.rule for f in check(self.root)], ["link"])
        self.assertEqual(check(self.root)[0].line, 1)

    def test_undefined_rule(self):
        write(self.root, {"README.md": "line\nsee BR-09 and BR-01.7\n"})
        found = check(self.root)
        self.assertEqual(sorted(f.detail for f in found), ["BR-01.7", "BR-09"])
        self.assertTrue(all(f.rule == "br" and f.line == 2 for f in found))

    def test_missing_adr(self):
        write(self.root, {"README.md": "ADR-0042\n"})
        self.assertEqual(self.rules(), [("adr", "ADR-0042")])

    def test_dependency_cycle(self):
        index = GOOD["docs/tasks/INDEX.md"] + (
            "| [T-003](V0/T-003-c.md) | C | T-004 | todo | |\n"
            "| [T-004](V0/T-004-d.md) | D | T-001, T-003 | todo | |\n"
        )
        write(self.root, {
            "docs/tasks/INDEX.md": index,
            "docs/tasks/V0/T-003-c.md": "---\nid: T-003\nsize: S\n---\n",
            "docs/tasks/V0/T-004-d.md": "---\nid: T-004\nsize: L\n---\n",
        })
        found = check(self.root)
        self.assertEqual([f.rule for f in found], ["task"])
        self.assertIn("cycle", found[0].detail)

    def test_missing_dependency(self):
        index = GOOD["docs/tasks/INDEX.md"] + "| [T-003](V0/T-003-c.md) | C | T-099 | todo | |\n"
        write(self.root, {"docs/tasks/INDEX.md": index, "docs/tasks/V0/T-003-c.md": "---\nid: T-003\nsize: S\n---\n"})
        self.assertEqual(self.rules(), [("task", "T-003 depends on unknown T-099")])

    def test_task_id_mismatch(self):
        write(self.root, {"docs/tasks/V0/T-002-b.md": "---\nid: T-020\nsize: M\n---\n"})
        self.assertEqual(self.rules(), [("task", "T-002 file has id T-020")])

    def test_open_task_needs_a_size(self):
        # T-001 is done and has no size either: finished tasks of older projects are fine.
        write(self.root, {"docs/tasks/V0/T-002-b.md": "---\nid: T-002\n---\nsize: M\n"})
        self.assertEqual(self.rules(), [("task", "T-002 has no size")])

    def test_components_of_a_task(self):
        def stack(*names):
            write(self.root, {".maker-kit/stack/stack.json": json.dumps({"components": [{"name": n} for n in names]})})

        stack("web")
        self.assertEqual(self.rules(), [])  # one component: nothing to say
        stack("web", "api")
        self.assertEqual(self.rules(), [("task", "T-002 names no component")])
        write(self.root, {"docs/tasks/V0/T-002-b.md": "---\nid: T-002\nsize: M\ncomponents: [api, mail]\n---\n"})
        self.assertEqual(self.rules(), [("task", "T-002 names unknown component mail")])

    def test_invalid_size(self):
        for size in ("XL", "", "s"):
            write(self.root, {"docs/tasks/V0/T-002-b.md": f"---\nid: T-002\nsize: {size}\n---\n"})
            self.assertEqual(self.rules(), [("task", f"T-002 has invalid size {size!r}")])

    def test_placeholder_leftover(self):
        write(self.root, {".firebaserc": "{}\n", "firebase.json": '{"project": "{{FIREBASE_PROJECT}}"}\n'})
        self.assertEqual(self.rules(), [("placeholder", "{{FIREBASE_PROJECT}}")])

    def test_github_expressions_are_not_placeholders(self):
        self.assertNotIn("placeholder", [f.rule for f in check(self.root)])

    def test_fill_marker_leftover(self):
        write(self.root, {"docs/PRODUCT.md": "# P\n<!-- fill T:vision: one paragraph -->\n"})
        self.assertEqual([(f.rule, f.line) for f in check(self.root)], [("fill", 2)])


    def test_app_name_placeholder_leftover(self):
        write(self.root, {"docs/PRODUCT.md": "# <App name> — Product\n"})
        self.assertEqual([(f.rule, f.line) for f in check(self.root)], [("fill", 1)])

    def test_fill_marker_inside_code_fence(self):
        write(self.root, {"docs/DATA_MODEL.md": "# D\n```\n<!-- fill T:data: tree -->\n```\n"})
        self.assertEqual([(f.rule, f.line) for f in check(self.root)], [("fill", 3)])

    def test_template_tokens_leftover(self):
        write(self.root, {"AGENTS.md": "under `<root collection>/{uid}`\nfile app_<locale>.arb in packages/<engine>\n"})
        self.assertEqual([(f.rule, f.line) for f in check(self.root)], [("fill", 1), ("fill", 2)])

if __name__ == "__main__":
    unittest.main()
