import contextlib
import io
import json
import shutil
import subprocess
import re
import tempfile
import unittest
from pathlib import Path

from tests import _paths  # noqa: F401
from tests.fixtures_state import state
from render import DEFAULT_STACK, STACKS, TEMPLATES, load_stack, main, render_tree

ROOT = Path(__file__).resolve().parent.parent
GENERIC = TEMPLATES / "generic"
GUIDED = TEMPLATES / "guided"
ALL_STACKS = sorted(p for p in STACKS.iterdir() if p.is_dir())
OUTCOMES = ROOT / "skills" / "app-bootstrap" / "outcomes.md"
DOMAIN_WORDS = re.compile(r"magazzino|rifornimento|banco\b|movimento|BR-1[0-9]", re.I)


def render(engine: bool, kind: str = "generic") -> Path:
    out = Path(tempfile.mkdtemp())
    s = state(engine)
    stack = load_stack(s["stack"])
    render_tree([TEMPLATES / kind, stack.root / kind], out, s["vars"], s["flags"], stack=stack)
    return out


class GenericTemplatesTest(unittest.TestCase):
    def test_render_with_and_without_engine(self):
        for engine in (True, False):
            out = render(engine)
            for path in out.rglob("*.json"):
                json.loads(path.read_text())
            workflow = (out / ".github" / "workflows" / "android-apk.yml").read_text()
            self.assertIn("${{ github.run_number }}", workflow)
            self.assertIn("3.44.6", workflow)
            settings = json.loads((out / ".claude" / "settings.json").read_text())
            self.assertTrue(settings["enabledPlugins"]["maker-kit@maker-kit"])
            self.assertIn("Bash(git push origin main)", settings["permissions"]["allow"])
            self.assertIn("Bash(firebase apps:create*)", settings["permissions"]["deny"])
            deny = settings["permissions"]["deny"]
            self.assertIn("Read(~/.demo/**)", deny)
            self.assertIn("Bash(cat ~/.demo/*)", deny)
            self.assertNotIn("auth", json.loads((out / "firebase.json").read_text()))
            self.assertIn('--only auth,firestore,storage "npm', (out / "docs" / "WORKFLOW.md").read_text())
            rules = (out / "firestore.rules").read_text()
            self.assertIn("match /businesses/{ownerId}", rules)

    def test_no_engine_leaves_no_engine_traces(self):
        out = render(False)
        for path in out.rglob("*"):
            if path.is_file():
                text = path.read_text()
                self.assertNotIn("demo_engine", text, path)
                self.assertNotIn("packages/", text, path)

    def test_engine_appears_when_enabled(self):
        out = render(True)
        self.assertIn("packages/demo_engine", (out / "docs" / "WORKFLOW.md").read_text())
        self.assertIn(
            "(cd packages/demo_engine && dart run build_runner build -d)",
            (out / "docs" / "WORKFLOW.md").read_text(),
        )
        self.assertIn("packages/demo_engine", (out / ".github" / "workflows" / "android-apk.yml").read_text())

    @unittest.skipUnless(shutil.which("dart"), "dart not installed")
    def test_rendered_dart_is_formatted(self):
        for engine in (True, False):
            out = render(engine)
            result = subprocess.run(
                ["dart", "format", "--output=none", "--set-exit-if-changed", str(out / "tool" / "check_layers.dart")],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, f"ENGINE={engine}: {result.stdout}{result.stderr}")

    def test_templates_have_no_domain_words(self):
        for folder in (GENERIC, GUIDED, *ALL_STACKS):
            for path in folder.rglob("*"):
                if path.is_file():
                    match = DOMAIN_WORDS.search(path.read_text())
                    self.assertIsNone(match, f"{path}: {match and match.group(0)}")


class GuidedTemplatesTest(unittest.TestCase):
    def test_fill_markers_reference_known_topics(self):
        known = re.compile(r"^\| `(T:[a-z0-9-]+)`", re.M)
        topics = set(known.findall(OUTCOMES.read_text()))
        topics |= set(known.findall((STACKS / "flutter-firebase" / "outcomes.md").read_text()))
        self.assertTrue(topics)
        for path in render(True, "guided").rglob("*.md"):
            for topic in re.findall(r"<!-- fill (T:[a-z0-9-]+)", path.read_text()):
                self.assertIn(topic, topics, path)

    def test_every_guided_doc_has_fill_markers(self):
        for path in render(True, "guided").rglob("*.md"):
            self.assertIn("<!-- fill", path.read_text(), path)


class StackProfilesTest(unittest.TestCase):
    FILES = ("outcomes.md", "setup.md", "tasks.md", "build.md", "agents.md", "vars.json")
    # Technology names that belong to a profile, never to the core.
    STACK_WORDS = re.compile(r"flutter|firebase(?!_)|firestore|\bdart\b(?!__)|\bcubit|crashlytics|\bapk\b|\.arb\b", re.I)

    def test_profiles_are_complete(self):
        self.assertIn(DEFAULT_STACK, [p.name for p in ALL_STACKS])
        included = set()
        for path in TEMPLATES.rglob("*"):
            if path.is_file():
                included |= set(re.findall(r"\{\{> ([a-z0-9-]+)\}\}", path.read_text()))
        for root in ALL_STACKS:
            for name in self.FILES:
                self.assertTrue((root / name).exists(), f"{root.name}/{name}")
            self.assertEqual(set(load_stack(root.name).fragments), included, root.name)
            for role in ("Planner", "Implementer", "Reviewer"):
                self.assertIn(f"## {role}\n", (root / "agents.md").read_text())

    def test_core_names_no_technology(self):
        core = [p for p in TEMPLATES.rglob("*") if p.is_file()]
        core += [ROOT / "skills" / n / "SKILL.md" for n in ("build", "plan-epic", "task-format")]
        core += [OUTCOMES, *(ROOT / "agents").glob("*.md")]
        for path in core:
            match = self.STACK_WORDS.search(path.read_text().replace(DEFAULT_STACK, ""))
            self.assertIsNone(match, f"{path}: {match and match.group(0)}")

    def test_state_without_stack_uses_the_default_profile(self):
        old = state(True)
        del old["stack"]
        folder = Path(tempfile.mkdtemp())
        (folder / "state.json").write_text(json.dumps(old))
        args = ["--kind", "generic", "--state", str(folder / "state.json"), "--out", str(folder / "out")]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(args), 0)
        self.assertTrue((folder / "out" / "firebase.json").exists())


if __name__ == "__main__":
    unittest.main()
