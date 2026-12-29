import contextlib
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests import _paths  # noqa: F401
import adopt
import stack_profile
from tests.fixtures_state import state
from tests.test_stack_profile import checks, component, config
from render import TEMPLATES, load_stack, render_tree


class Repo(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.write({"src/a.ts": "one\ntwo\n", "package.json": "{}", ".mcp.json": '{"mcpServers": {"mine": {}}}',
                    ".claude/settings.json": '{"permissions": {"deny": ["Bash(rm:*)"]}}'})
        self.git("init", "-qb", "main")
        self.commit()
        self.base = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                              cwd=self.root, capture_output=True, text=True, check=True).stdout

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def write(self, files):
        for name, text in files.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text)

    def ledger(self, **entry):
        base = {"id": "D-001", "topic": "T:data", "kind": "fact", "statement": "s", "evidence": ["src/a.ts:2"], "doubt": "", "status": "read"}
        self.write({".maker-kit/deductions.json": json.dumps([{**base, **entry}])})


class LedgerTest(Repo):
    def problems(self, **entry):
        self.ledger(**entry)
        return " ".join(adopt.check_ledger(self.root))

    def test_a_plain_fact_needs_no_question(self):
        self.assertEqual(self.problems(), "")

    def test_doubts_and_intents_must_be_asked(self):
        for entry in ({"doubt": "two versions"}, {"kind": "intent"}, {"topic": "T:domain"}, {"topic": "T:rules"}, {"evidence": []}):
            self.assertIn("ask the owner", self.problems(**entry), entry)
        self.assertIn("still open", self.problems(status="open"))

    def test_settled_needs_a_logged_answer(self):
        self.assertIn("without the owner's answer", self.problems(kind="intent", status="confirmed", answer="Q1"))
        self.write({"docs/interview/ADOPT.md": "Q1 — Title: yes\n"})
        self.assertEqual(self.problems(kind="intent", status="confirmed", answer="Q1"), "")
        self.assertIn("without", self.problems(kind="intent", status="confirmed", answer="Q2"))

    def test_bugs_and_unknowns_lead_somewhere(self):
        self.write({"docs/interview/ADOPT.md": "Q1 — Title: a bug\n", "docs/tasks/INDEX.md": "T-001"})
        self.assertIn("needs its task", self.problems(status="bug", answer="Q1"))
        self.assertEqual(self.problems(status="bug", answer="Q1", goes_to="T-001"), "")
        self.assertIn("open question", self.problems(status="unknown", answer="Q1"))

    def test_evidence_must_exist(self):
        self.assertIn("does not exist", self.problems(evidence=["src/b.ts:1"]))
        self.assertIn("past the end", self.problems(evidence=["src/a.ts:9"]))


class GuaranteesTest(Repo):
    def test_only_documents_and_settings_may_change(self):
        self.write({"docs/X.md": "x", "AGENTS.md": "x", ".maker-kit/stack/stack.json": "{}"})
        self.assertEqual(adopt.check_changes(self.root, self.base), [])
        self.write({"src/a.ts": "changed", "src/new.ts": "x"})
        self.commit()
        self.assertEqual(len(adopt.check_changes(self.root, self.base)), 2)

    def test_existing_rules_survive_the_merge(self):
        self.assertEqual(adopt.check_settings(self.root, self.base), [])
        self.write({".mcp.json": '{"mcpServers": {}}', ".claude/settings.json": '{"permissions": {"deny": []}}'})
        self.assertEqual(len(adopt.check_settings(self.root, self.base)), 2)

    def test_incoming_files_must_be_merged(self):
        self.ledger()
        self.assertEqual(adopt.check(self.root, self.base), [])
        templates = self.root.parent / (self.root.name + "-t")
        self.addCleanup(shutil.rmtree, templates)
        templates.mkdir()
        (templates / ".mcp.json").write_text("{}")
        render_tree([templates], self.root, {}, {}, incoming=self.root / adopt.INCOMING)
        self.assertIn("mine", (self.root / ".mcp.json").read_text())
        self.assertEqual(adopt.check(self.root, self.base), [".maker-kit/incoming/.mcp.json: not merged yet"])

    def test_survey_names_secrets_without_showing_them(self):
        self.write({".env": "TOKEN=hunter2\n", ".env.example": "TOKEN=\n", "vercel.json": "{}", "src/k.ts": "const k = 'ghp_abcdefghij'\n"})
        self.commit()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(adopt.survey(self.root), 0)
        text = out.getvalue()
        secrets = text.split("may hold secrets")[1].split("##")[0]
        self.assertIn("- .env\n", secrets)
        self.assertIn("src/k.ts", secrets)
        self.assertNotIn(".env.example", secrets)
        self.assertNotIn("hunter2", text)
        self.assertNotIn("ghp_", text)
        self.assertIn("Vercel usually deploys by itself", text)


class ExistingProjectTest(Repo):
    def test_known_errors_may_only_decrease(self):
        by_name = {"allow": {"pattern": r"^FAIL (\S+)", "known": ["a", "b"]}}
        self.assertTrue(checks.judge(by_name, False, "FAIL a\nFAIL b\n")[0])
        self.assertIn("1 fixed", checks.judge(by_name, False, "\x1b[31mFAIL a\x1b[0m\n")[1])
        self.assertFalse(checks.judge(by_name, False, "FAIL a\nFAIL c\n")[0])
        self.assertFalse(checks.judge(by_name, False, "Segmentation fault\n")[0])
        by_count = {"allow": {"pattern": "error", "max": 2}}
        self.assertTrue(checks.judge(by_count, False, "error\nerror\n")[0])
        self.assertFalse(checks.judge(by_count, False, "error\n" * 3)[0])
        self.assertFalse(checks.judge({}, False, "error\n")[0])

    def test_proof_runs_on_a_clean_clone(self):
        allow = {"pattern": r"^FAIL (\S+)", "known": ["old"], "reason": "since before"}
        web = component("web", ".", manifest="package.json", checks=[
            {"name": "tracked", "run": "test -f src/a.ts && ! test -e untracked.txt"},
            {"name": "tests", "run": "echo FAIL old; exit 1", "allow": allow}])
        del web["scaffold"]
        self.write({"untracked.txt": "x"})
        with contextlib.redirect_stdout(io.StringIO()) as out:
            stack_profile.init(self.root)
            data = config(web, existing=True)
            (self.root / stack_profile.PROFILE / "stack.json").write_text(json.dumps(data))
            free, stack_profile.MIN_FREE_GB = stack_profile.MIN_FREE_GB, 0
            cache = self.root / "cache"
            cache.mkdir()
            try:
                code = stack_profile.prove(self.root, None, 20, cache)
            finally:
                stack_profile.MIN_FREE_GB = free
        self.assertEqual(code, 0, out.getvalue())
        unproven = [p for p in stack_profile.check(self.root) if "not proven" in p or "scaffold" in p]
        self.assertEqual(unproven, [])
        page = stack_profile.document(data, {"results": []})
        fixed = json.loads(json.dumps(data))
        del fixed["components"][0]["checks"][1]["allow"]  # a task fixed the error: nothing to regenerate
        (self.root / stack_profile.PROFILE / "stack.json").write_text(json.dumps(fixed))
        self.assertEqual([p for p in stack_profile.check(self.root) if "not proven" in p], [])
        self.assertEqual(stack_profile.document(fixed, {"results": []}), page)
        allow["known"].append("another")  # accepting more needs a new proof
        (self.root / stack_profile.PROFILE / "stack.json").write_text(json.dumps(data))
        self.assertIn("web: check not proven: echo FAIL old; exit 1", stack_profile.check(self.root))


class WorkingBranchTest(unittest.TestCase):
    def test_pull_request_mode(self):
        out = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out)
        s = state(False)
        stack = load_stack(s["stack"])
        render_tree([TEMPLATES / "generic", stack.root / "generic"], out, {**s["vars"], "BRANCH": "maker-kit", "BASE_BRANCH": "master"},
                    {**s["flags"], "PR": True, "ADOPTED": True}, stack=stack)
        rules = json.loads((out / ".claude" / "settings.json").read_text())["permissions"]
        self.assertIn("Bash(git push origin maker-kit)", rules["allow"])
        self.assertNotIn("Bash(git push origin main)", rules["allow"])
        self.assertIn("Bash(git push origin master*)", rules["deny"])
        self.assertIn("Bash(gh pr merge:*)", rules["deny"])
        workflow = (out / "docs" / "WORKFLOW.md").read_text()
        self.assertIn("This project existed before maker-kit", workflow)
        self.assertNotIn("push origin main", workflow)
        shutil.rmtree(out)
        render_tree([TEMPLATES / "generic", stack.root / "generic"], out, {**s["vars"], "BRANCH": "maker-kit", "BASE_BRANCH": "master"},
                    s["flags"], stack=stack)  # no pull requests: the base is still the owner's
        rules = json.loads((out / ".claude" / "settings.json").read_text())["permissions"]
        self.assertIn("Bash(git push origin master*)", rules["deny"])
        self.assertNotIn("Bash(gh pr create:*)", rules["allow"])


if __name__ == "__main__":
    unittest.main()
