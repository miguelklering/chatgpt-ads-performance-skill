"""Static checks on the skill package (frontmatter, links, secrets)."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skill" / "chatgpt-ads-performance"


class SkillStructure(unittest.TestCase):
    def setUp(self):
        self.text = (SKILL / "SKILL.md").read_text(encoding="utf-8")

    def test_frontmatter(self):
        match = re.match(r"^---\nname: ([a-z0-9-]+)\ndescription: (.+?)\n---\n", self.text, re.S)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), SKILL.name)
        self.assertLessEqual(len(match.group(2)), 1024)

    def test_referenced_files_exist(self):
        for ref in set(re.findall(r"((?:references|scripts)/[\w-]+\.(?:md|py|json))", self.text)):
            self.assertTrue((SKILL / ref).exists(), ref)

    def test_every_reference_is_linked(self):
        for path in (SKILL / "references").glob("*.md"):
            self.assertIn(f"references/{path.name}", self.text, path.name)

    def test_no_secrets(self):
        pattern = re.compile(r"(sk-[A-Za-z0-9]{20,}|whsec_[A-Za-z0-9+/]{40,})")
        for path in ROOT.rglob("*"):
            if path.is_file() and ".git" not in path.parts and path.suffix in {".md", ".py", ".json", ".yaml", ".yml"}:
                self.assertIsNone(pattern.search(path.read_text(encoding="utf-8", errors="ignore")), str(path))


if __name__ == "__main__":
    unittest.main()
