"""Tests for the floodready CLI (in-process, no network)."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from floodready.cli import main


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:  # argparse errors / --help / --version
            code = exc.code if isinstance(exc.code, int) else 0
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def test_assess_text(self):
        code, out, _ = run_cli(
            ["assess", "--rain-mm", "80", "--river-cm", "260", "--bankfull-cm", "300"]
        )
        self.assertEqual(code, 0)
        self.assertIn("Siaga", out)
        self.assertIn("Recommended actions", out)

    def test_assess_json(self):
        code, out, _ = run_cli(
            ["assess", "--rain-mm", "10", "--river-cm", "100", "--json"]
        )
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["level"], "Normal")
        self.assertEqual(data["rain_mm"], 10)

    def test_assess_upstream_json(self):
        code, out, _ = run_cli(
            [
                "assess", "--rain-mm", "80", "--river-cm", "200",
                "--upstream-rain-mm", "120", "--json",
            ]
        )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["level"], "Awas")

    def test_gobag_text(self):
        code, out, _ = run_cli(["gobag", "--adults", "2", "--children", "1"])
        self.assertEqual(code, 0)
        self.assertIn("Go-bag checklist", out)
        self.assertIn("27 litres", out)  # 3 people x 3 L x 3 days

    def test_gobag_json_flag(self):
        code, out, _ = run_cli(
            ["gobag", "--adults", "2", "--pets", "1", "--medical", "--json"]
        )
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["household"]["people"], 2)
        names = [i["name"] for i in data["items"]]
        self.assertTrue(any("medication" in n.lower() for n in names))
        self.assertTrue(any("pet food" in n.lower() for n in names))

    def test_gobag_markdown_checkboxes(self):
        code, out, _ = run_cli(["gobag", "--adults", "1", "--format", "markdown"])
        self.assertEqual(code, 0)
        self.assertIn("- [ ]", out)
        self.assertIn("# Go-bag checklist", out)

    def test_invalid_value_exits_2_with_error(self):
        code, _, err = run_cli(["assess", "--rain-mm", "-5", "--river-cm", "100"])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_empty_household_exits_2(self):
        code, _, err = run_cli(["gobag", "--adults", "0"])
        self.assertEqual(code, 2)
        self.assertIn("at least 1 person", err)

    def test_missing_required_argument_exits_2(self):
        code, _, _ = run_cli(["assess", "--rain-mm", "10"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
