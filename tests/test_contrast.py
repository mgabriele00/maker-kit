import unittest
from pathlib import Path

from tests import _paths  # noqa: F401
from contrast_check import check_tables, contrast

TABLE = """### 2.2 Colour tokens

| Role (M3 `ColorScheme`) | Light | Dark |
|---|---|---|
| primary (Brand) | `#E3A53A` | `#1E2A3A` |
| onPrimary | `#FFFFFF` | `#FFFFFF` |
| surface | `#FBF8F1` | `#12161D` |
| onSurface | `#1E2A3A` | `#ECE7DC` |
| onSurfaceVariant | `#4A5260` | `#BFC4CC` |
"""


class ContrastTest(unittest.TestCase):
    def test_black_on_white_is_21(self):
        self.assertAlmostEqual(contrast("#000000", "#FFFFFF"), 21.0, places=2)

    def test_symmetric(self):
        self.assertAlmostEqual(contrast("#1E2A3A", "#FBF8F1"), contrast("#FBF8F1", "#1E2A3A"))

    def test_ink_on_paper_passes(self):
        self.assertGreaterEqual(contrast("#1E2A3A", "#FBF8F1"), 4.5)

    def test_failing_pair_reported_with_theme(self):
        failures = check_tables(TABLE)
        self.assertEqual(len(failures), 1)
        self.assertIn("light", failures[0])
        self.assertIn("onPrimary on primary", failures[0])

    def test_no_table_is_an_error(self):
        self.assertEqual(check_tables("# nothing"), ["no colour token table found"])

    def test_stokko_tokens_pass(self):
        stokko = Path(__file__).resolve().parents[2] / "stokko" / "docs" / "UI_UX.md"
        if not stokko.exists():
            self.skipTest("Stokko repo not next to maker-kit")
        self.assertEqual(check_tables(stokko.read_text()), [])


if __name__ == "__main__":
    unittest.main()
