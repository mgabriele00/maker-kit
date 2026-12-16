import json
import shutil
import subprocess
import re
import tempfile
import unittest
from pathlib import Path

from tests import _paths  # noqa: F401
from tests.fixtures_state import state
from render import render_tree

ROOT = Path(__file__).resolve().parent.parent
GENERIC = ROOT / "skills" / "app-bootstrap" / "templates" / "generic"
GUIDED = ROOT / "skills" / "app-bootstrap" / "templates" / "guided"
OUTCOMES = ROOT / "skills" / "app-bootstrap" / "outcomes.md"
DOMAIN_WORDS = re.compile(r"magazzino|rifornimento|banco\b|movimento|BR-1[0-9]", re.I)


def render(engine: bool) -> Path:
    out = Path(tempfile.mkdtemp())
    s = state(engine)
    render_tree(GENERIC, out, s["vars"], s["flags"])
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
        for folder in (GENERIC, GUIDED):
            for path in folder.rglob("*"):
                if path.is_file():
                    match = DOMAIN_WORDS.search(path.read_text())
                    self.assertIsNone(match, f"{path}: {match and match.group(0)}")


@unittest.skipUnless(OUTCOMES.exists(), "outcomes.md is written in a later task")
class GuidedTemplatesTest(unittest.TestCase):
    def test_fill_markers_reference_known_topics(self):
        topics = set(re.findall(r"`(T:[a-z0-9-]+)`", OUTCOMES.read_text()))
        self.assertTrue(topics)
        for path in GUIDED.rglob("*.md"):
            for topic in re.findall(r"<!-- fill (T:[a-z0-9-]+)", path.read_text()):
                self.assertIn(topic, topics, path)

    def test_every_guided_doc_has_fill_markers(self):
        for path in GUIDED.rglob("*.md"):
            if path.name != "0000-template.md":
                self.assertIn("<!-- fill", path.read_text(), path)


if __name__ == "__main__":
    unittest.main()
