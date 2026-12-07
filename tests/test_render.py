import tempfile
import unittest
from pathlib import Path

from tests import _paths  # noqa: F401
from render import RenderError, render_text, render_tree


class RenderTextTest(unittest.TestCase):
    def test_replaces_vars(self):
        self.assertEqual(render_text("{{APP_NAME}} app", {"APP_NAME": "Stokko"}, {}), "Stokko app")

    def test_keeps_github_expressions(self):
        text = "build-number=${{ github.run_number }} name={{APP_SLUG}}"
        self.assertEqual(
            render_text(text, {"APP_SLUG": "stokko"}, {}),
            "build-number=${{ github.run_number }} name=stokko",
        )

    def test_conditional_block_kept(self):
        text = "a\n{{#ENGINE}}engine {{APP_SLUG}}\n{{/ENGINE}}b\n"
        self.assertEqual(render_text(text, {"APP_SLUG": "x"}, {"ENGINE": True}), "a\nengine x\nb\n")

    def test_conditional_block_removed(self):
        text = "a\n{{#ENGINE}}engine {{NOT_SET}}\n{{/ENGINE}}b\n"
        self.assertEqual(render_text(text, {}, {"ENGINE": False}), "a\nb\n")

    def test_standalone_block_lines_leave_no_blank_lines(self):
        text = "a\n{{#ENGINE}}\n  engine\n{{/ENGINE}}\nb\n"
        self.assertEqual(render_text(text, {}, {"ENGINE": True}), "a\n  engine\nb\n")
        self.assertEqual(render_text(text, {}, {"ENGINE": False}), "a\nb\n")

    def test_inverted_block(self):
        text = "{{^ENGINE}}domain{{/ENGINE}}{{#ENGINE}}engine{{/ENGINE}}"
        self.assertEqual(render_text(text, {}, {"ENGINE": False}), "domain")
        self.assertEqual(render_text(text, {}, {"ENGINE": True}), "engine")

    def test_unresolved_placeholder_fails(self):
        with self.assertRaises(RenderError):
            render_text("{{NOPE}}", {}, {})

    def test_unknown_flag_fails(self):
        with self.assertRaises(RenderError):
            render_text("{{#NOPE}}x{{/NOPE}}", {}, {})

    def test_unbalanced_block_fails(self):
        with self.assertRaises(RenderError):
            render_text("{{#ENGINE}}x", {}, {"ENGINE": True})


class RenderTreeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.templates = base / "t"
        self.out = base / "o"
        (self.templates / "docs").mkdir(parents=True)
        (self.templates / "docs" / "CI.md.tmpl").write_text("repo {{GITHUB_REPO}}\n")
        (self.templates / ".mcp.json").write_text("{}\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_tmpl_suffix_stripped(self):
        written = render_tree(self.templates, self.out, {"GITHUB_REPO": "o/r"}, {})
        self.assertEqual((self.out / "docs" / "CI.md").read_text(), "repo o/r\n")
        self.assertTrue((self.out / ".mcp.json").exists())
        self.assertEqual(len(written), 2)

    def test_refuses_overwrite(self):
        (self.out / "docs").mkdir(parents=True)
        (self.out / "docs" / "CI.md").write_text("owner edit\n")
        with self.assertRaises(RenderError):
            render_tree(self.templates, self.out, {"GITHUB_REPO": "o/r"}, {})
        self.assertEqual((self.out / "docs" / "CI.md").read_text(), "owner edit\n")
        render_tree(self.templates, self.out, {"GITHUB_REPO": "o/r"}, {}, force=True)
        self.assertEqual((self.out / "docs" / "CI.md").read_text(), "repo o/r\n")


if __name__ == "__main__":
    unittest.main()
