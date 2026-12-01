"""Tests for check_charts.py. Run with: python3 -m unittest discover -s .github/scripts"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("check_charts", HERE / "check_charts.py")
check_charts = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_charts)

CHART_YAML = "apiVersion: v2\nname: demo\ndescription: A demo\nversion: 0.1.0\nappVersion: v1.0.0\n"


class ChartContractTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.chart = Path(tmp.name) / "demo"
        (self.chart / "tests").mkdir(parents=True)
        (self.chart / "Chart.yaml").write_text(CHART_YAML)
        for name in [*check_charts.REQUIRED_FILES, "tests/demo_test.yaml"]:
            (self.chart / name).write_text("")

    def test_a_complete_chart_passes(self):
        self.assertEqual(check_charts.problems(self.chart), [])

    def test_each_missing_file_is_named(self):
        for name in check_charts.REQUIRED_FILES:
            (self.chart / name).unlink()
            self.assertIn(f"demo/{name} is missing", "\n".join(check_charts.problems(self.chart)))
            (self.chart / name).write_text("")

    def test_a_chart_without_unit_tests_fails(self):
        (self.chart / "tests/demo_test.yaml").unlink()
        self.assertIn("no `*_test.yaml`", "\n".join(check_charts.problems(self.chart)))

    def test_bad_chart_yaml_is_reported(self):
        for old, new, expected in (
            ("name: demo", "name: other", "must match the directory name"),
            ("apiVersion: v2", "apiVersion: v1", "must be v2"),
            ("version: 0.1.0", "version: 1.0", "not a semantic version"),
            ("appVersion: v1.0.0\n", "", "no top-level `appVersion`"),
            ("description: A demo\n", "", "no top-level `description`"),
        ):
            (self.chart / "Chart.yaml").write_text(CHART_YAML.replace(old, new))
            self.assertIn(expected, "\n".join(check_charts.problems(self.chart)), expected)


if __name__ == "__main__":
    unittest.main()
