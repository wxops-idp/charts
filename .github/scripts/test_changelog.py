"""Tests for changelog.py. Run with: python3 -m unittest discover -s .github/scripts"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("changelog", HERE / "changelog.py")
changelog = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(changelog)

README = f"""# Charts

{changelog.TABLE_START}
{changelog.TABLE_END}

After the table.
"""


class ChartTableTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name, extra in (("alive", ""), ("old", "deprecated: true\n")):
            (self.root / name).mkdir()
            (self.root / name / "Chart.yaml").write_text(
                f"name: {name}\ndescription: A | demo\nversion: 0.1.0\nappVersion: v1.0.0\n{extra}"
            )
            (self.root / name / "CHANGELOG.md").write_text(f"# {name} changelog\n\n## 0.1.0 - 2026-10-19\n\nFirst.\n")
        self.readme = self.root / "README.md"
        self.readme.write_text(README)
        for attribute, value in (("ROOT", self.root), ("ROOT_README", self.readme)):
            self.addCleanup(setattr, changelog, attribute, getattr(changelog, attribute))
            setattr(changelog, attribute, value)

    def lines(self):
        changelog.generate()
        return self.readme.read_text().split("\n")

    def row(self, name):
        return next(line for line in self.lines() if line.startswith(f"| [`{name}`]"))

    def test_table_has_a_blank_line_on_both_sides(self):
        # Without them kramdown, which renders the chart site, shows the table as raw text.
        lines = self.lines()
        rows = [number for number, line in enumerate(lines) if line.startswith("|")]
        self.assertEqual(lines[rows[0] - 1], "")
        self.assertEqual(lines[rows[-1] + 1], "")
        self.assertEqual(lines[rows[-1] + 2], changelog.TABLE_END)

    def test_generating_twice_changes_nothing(self):
        self.assertTrue(changelog.generate())
        self.assertFalse(changelog.generate())

    def test_only_a_deprecated_chart_is_marked_archived(self):
        self.assertIn("/tree/main/old) (archived) |", self.row("old"))
        self.assertNotIn("(archived)", self.row("alive"))

    def test_hand_written_description_survives_for_an_archived_chart(self):
        changelog.generate()
        self.readme.write_text(self.readme.read_text().replace("(archived) | A \\| demo |", "(archived) | By hand |"))
        self.assertIn("| By hand |", self.row("old"))
        self.assertEqual(self.row("old").count("(archived)"), 1)


if __name__ == "__main__":
    unittest.main()
