"""Importing agents from Okta and Microsoft Entra user exports."""

import contextlib
import io
import os
import tempfile
import unittest

from agent_workforce.__main__ import main
from agent_workforce.presets import read_export

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OKTA = os.path.join(HERE, "examples", "okta-users.csv")
ENTRA = os.path.join(HERE, "examples", "entra-users.csv")


class ReadTests(unittest.TestCase):
    def test_okta_maps_columns_and_leaves_out_deprovisioned(self):
        rows, disabled = read_export(OKTA, "okta", manager="ops@acme.com", budget="300", match="bot")
        self.assertEqual(disabled, 1)
        self.assertEqual([r["agent_id"] for _, r in rows], ["support-bot@acme.com", "invoice-bot@acme.com"])
        first, second = rows[0][1], rows[1][1]
        self.assertEqual(
            (first["role"], first["manager"], first["cost_center"], first["start"]),
            ("tier-1 support", "maria@acme.com", "CX", "2026-09-02"),
        )
        self.assertEqual(second["manager"], "ops@acme.com")  # the export had none; the default fills it

    def test_entra_uses_display_name_when_no_title(self):
        rows, disabled = read_export(ENTRA, "entra", budget="100", match="agent")
        self.assertEqual(disabled, 1)
        by_id = {r["agent_id"]: r for _, r in rows}
        self.assertEqual(by_id["report-agent@acme.onmicrosoft.com"]["role"], "Report Agent")
        self.assertEqual(by_id["triage-agent@acme.onmicrosoft.com"]["start"], "2026-11-03")
        self.assertNotIn("dev@acme.com", by_id)

    def test_wrong_file_is_named(self):
        with self.assertRaisesRegex(ValueError, "does not look like an okta export"):
            read_export(ENTRA, "okta")
        with self.assertRaisesRegex(ValueError, "no active accounts matching 'zzz'"):
            read_export(OKTA, "okta", match="zzz")


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = os.path.join(self.tmp.name, "w.json")

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main([*argv, "--store", self.store])
        return code, out.getvalue()

    def test_import_from_entra_then_rerun_is_unchanged(self):
        args = ("import", "agents", ENTRA, "--from", "entra", "--match", "agent", "--monthly-budget", "250")
        code, out = self.cli(*args, "--manager", "it-lead@acme.com")
        self.assertEqual(code, 0, out)
        self.assertIn("2 added", out)
        self.assertIn("left out 1 disabled account(s)", out)
        code, out = self.cli(*args, "--manager", "it-lead@acme.com")
        self.assertIn("0 added, 0 updated, 2 unchanged", out)
        self.assertIn("it-lead@acme.com", self.cli("roster")[1])

    def test_refusals_change_nothing(self):
        code, out = self.cli("import", "agents", OKTA, "--from", "okta", "--monthly-budget", "100")
        self.assertEqual(code, 1)
        self.assertIn("invoice-bot@acme.com: manager is empty (give --manager)", out)
        self.assertFalse(os.path.exists(self.store))  # nothing saved
        code, out = self.cli("import", "agents", OKTA, "--from", "okta")
        self.assertIn("needs --monthly-budget", out)
        code, out = self.cli("import", "spend", OKTA, "--from", "okta", "--monthly-budget", "1")
        self.assertIn("agents only", out)


if __name__ == "__main__":
    unittest.main()
