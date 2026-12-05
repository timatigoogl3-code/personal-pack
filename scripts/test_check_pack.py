"""Tests for check_pack. Run: python -m unittest discover -s scripts"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import check_pack  # noqa: E402

SKILL = """---
name: demo-skill
description: Use when testing the pack checker.
---

# Demo

Some body.
"""


def make_pack(root: Path, skill: str = SKILL, manifest_skills: list[str] | None = None) -> Path:
    pack = root / "pack"
    skill_dir = pack / "skills" / "demo-skill"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(skill, encoding="utf-8")
    manifest = pack / ".claude-plugin" / "marketplace.json"
    manifest.parent.mkdir()
    entries = ["./skills/demo-skill"] if manifest_skills is None else manifest_skills
    manifest.write_text(json.dumps({"plugins": [{"name": "demo", "skills": entries}]}), encoding="utf-8")
    return pack


class CheckPackTests(unittest.TestCase):
    def codes(self, pack: Path) -> list[str]:
        return [issue.code for issue in check_pack.check(pack)[0]]

    def test_valid_pack(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.codes(make_pack(Path(tmp))), [])

    def test_missing_skills_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.codes(Path(tmp)), ["layout"])

    def test_name_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = SKILL.replace("name: demo-skill", "name: other-skill")
            self.assertIn("name", self.codes(make_pack(Path(tmp), skill)))

    def test_long_description(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = SKILL.replace("Use when testing the pack checker.", "x" * 1100)
            self.assertIn("description", self.codes(make_pack(Path(tmp), skill)))

    def test_manifest_points_nowhere(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn("manifest", self.codes(make_pack(Path(tmp), manifest_skills=["./skills/missing"])))

    def test_token_stats(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, stats = check_pack.check(make_pack(Path(tmp)))
            self.assertEqual(len(stats), 1)
            self.assertGreater(stats[0].body_tokens, 0)
            self.assertGreater(stats[0].description_tokens, 0)

    def test_cli_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(check_pack.main([str(make_pack(Path(tmp)))]), 0)


if __name__ == "__main__":
    unittest.main()
