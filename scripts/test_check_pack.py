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


class ParseFrontmatterTests(unittest.TestCase):
    def test_no_frontmatter(self):
        text = "# Title\n\nJust a body.\n"
        self.assertEqual(check_pack.parse_frontmatter(text), ({}, text))

    def test_empty_text(self):
        self.assertEqual(check_pack.parse_frontmatter(""), ({}, ""))

    def test_leading_blank_line_is_not_frontmatter(self):
        text = "\n---\nname: demo\n---\nbody"
        self.assertEqual(check_pack.parse_frontmatter(text), ({}, text))

    def test_fields_and_body(self):
        fields, body = check_pack.parse_frontmatter(
            "---\nname: demo\ndescription: Use when testing.\n---\n\n# Demo\nline two\n"
        )
        self.assertEqual(fields, {"name": "demo", "description": "Use when testing."})
        self.assertEqual(body, "\n# Demo\nline two")

    def test_delimiter_with_surrounding_whitespace(self):
        fields, body = check_pack.parse_frontmatter("  ---  \nname: demo\n  ---  \nbody")
        self.assertEqual(fields, {"name": "demo"})
        self.assertEqual(body, "body")

    def test_unterminated_frontmatter_returns_input(self):
        text = "---\nname: demo\nno closing delimiter"
        self.assertEqual(check_pack.parse_frontmatter(text), ({}, text))

    def test_empty_frontmatter(self):
        self.assertEqual(check_pack.parse_frontmatter("---\n---\nbody"), ({}, "body"))

    def test_quotes_are_stripped(self):
        fields, _ = check_pack.parse_frontmatter("---\nname: \"demo\"\nother: 'value'\n---\n")
        self.assertEqual(fields, {"name": "demo", "other": "value"})

    def test_value_may_contain_colon(self):
        fields, _ = check_pack.parse_frontmatter("---\ndescription: Use when: parsing a: b\n---\n")
        self.assertEqual(fields, {"description": "Use when: parsing a: b"})

    def test_key_characters(self):
        fields, _ = check_pack.parse_frontmatter("---\nmy-key_1: value\n---\n")
        self.assertEqual(fields, {"my-key_1": "value"})

    def test_empty_value(self):
        fields, _ = check_pack.parse_frontmatter("---\nname:\n---\n")
        self.assertEqual(fields, {"name": ""})

    def test_non_field_lines_are_skipped(self):
        fields, _ = check_pack.parse_frontmatter("---\nname: demo\n\n- a list item\n# a comment\nnot a field\n---\n")
        self.assertEqual(fields, {"name": "demo"})

    def test_duplicate_key_last_wins(self):
        fields, _ = check_pack.parse_frontmatter("---\nname: one\nname: two\n---\n")
        self.assertEqual(fields, {"name": "two"})

    def test_body_may_contain_delimiter(self):
        fields, body = check_pack.parse_frontmatter("---\nname: demo\n---\nbody\n---\nmore")
        self.assertEqual(fields, {"name": "demo"})
        self.assertEqual(body, "body\n---\nmore")

    def test_multiline_body_preserved(self):
        _, body = check_pack.parse_frontmatter("---\nname: demo\n---\nline one\nline two\nline three\n")
        self.assertEqual(body, "line one\nline two\nline three")

    def test_crlf_line_endings(self):
        fields, body = check_pack.parse_frontmatter("---\r\nname: demo\r\n---\r\nbody\r\n")
        self.assertEqual(fields, {"name": "demo"})
        self.assertEqual(body, "body")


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
