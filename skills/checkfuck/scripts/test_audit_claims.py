"""Tests for audit_claims. Run: python -m unittest discover -s scripts"""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))

import audit_claims  # noqa: E402


class AuditTests(unittest.TestCase):
    def statuses(self, text: str) -> list[str]:
        return [claim.status for claim in audit_claims.audit(text)]

    def test_bare_done_claim_is_suspect(self):
        self.assertEqual(self.statuses("Done! I fixed the retry logic and all tests pass."), ["SUSPECT"])

    def test_claim_with_command_is_evidence(self):
        self.assertEqual(self.statuses("Done. `pytest` exits 0."), ["EVIDENCE"])

    def test_claim_with_test_count_is_evidence(self):
        self.assertEqual(self.statuses("All tests pass: 44 passed."), ["EVIDENCE"])

    def test_claim_with_path_line_is_evidence(self):
        self.assertEqual(self.statuses("Fixed the key reuse at src/retry.py:31."), ["EVIDENCE"])

    def test_code_fence_is_not_a_claim(self):
        text = "```\n# all done, tests pass\n```\n"
        self.assertEqual(self.statuses(text), [])

    def test_question_is_not_a_claim(self):
        self.assertEqual(self.statuses("Is it done?"), [])

    def test_hedge_is_a_claim(self):
        self.assertEqual(self.statuses("It should work now."), ["SUSPECT"])

    def test_percentage_is_a_claim(self):
        self.assertEqual(self.statuses("Coverage is 87%."), ["SUSPECT"])

    def test_evidence_on_next_line(self):
        text = "All tests pass.\n```\n12 passed in 0.4s\n```\n"
        self.assertEqual(self.statuses(text), ["EVIDENCE"])

    def test_mixed(self):
        text = "Done.\n`pytest` exits 0.\nCoverage is 87%.\n"
        self.assertEqual(self.statuses(text), ["EVIDENCE", "SUSPECT"])


class CliTests(unittest.TestCase):
    def run_main(self, argv: list[str], text: str) -> tuple[int, str]:
        buffer = io.StringIO()
        with patch.object(sys, "stdin", io.StringIO(text)), redirect_stdout(buffer):
            code = audit_claims.main(argv)
        return code, buffer.getvalue()

    def test_exit_code_suspect(self):
        code, _ = self.run_main(["-"], "Done! Everything works.\n")
        self.assertEqual(code, 1)

    def test_exit_code_clean(self):
        code, _ = self.run_main(["-"], "`pytest` exits 0, 44 passed.\n")
        self.assertEqual(code, 0)

    def test_json_output(self):
        _, output = self.run_main(["--json", "-"], "Done.\n")
        payload = json.loads(output)
        self.assertEqual(payload["summary"], {"total": 1, "suspect": 1})

    def test_markdown_table(self):
        _, output = self.run_main(["-"], "Done.\n")
        self.assertIn("| # | Line | Claim | Status | Evidence |", output)


if __name__ == "__main__":
    unittest.main()
