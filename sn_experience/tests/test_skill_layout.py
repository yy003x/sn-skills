"""Skill Source 目录规范（AGENTS.md「Skill 目录规范」）：投影给各工具前的结构检查。"""
from __future__ import annotations

import re
import unittest

import yaml

from sn_experience import contracts
from sn_experience.projection import SKILLS_DIR

ALLOWED = frozenset({
    "SKILL.md", "agents", "assets", "config", "prompts", "references", "schemas", "scripts", "tests",
    "stages.yaml", "routing.yaml",
})
NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
MAX_DESCRIPTION = 1024
IMPORTS_ENGINE = re.compile(r"^\s*(?:from|import)\s+sn_experience\b", re.M)


def _frontmatter(text: str) -> dict:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    return (yaml.safe_load(match.group(1)) or {}) if match else {}


class SkillLayoutTest(unittest.TestCase):
    def test_skill_sources_follow_layout(self) -> None:
        config = contracts.load_config()
        skills = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir() and not p.name.startswith("."))
        self.assertTrue(skills)
        for skill in skills:
            with self.subTest(skill=skill.name):
                entries = {p.name for p in skill.iterdir() if not p.name.startswith(".") and p.name != "__pycache__"}
                self.assertLessEqual(entries, ALLOWED, f"未登记的顶层条目：{sorted(entries - ALLOWED)}")
                meta = _frontmatter((skill / "SKILL.md").read_text(encoding="utf-8"))
                self.assertEqual(meta.get("name"), skill.name, "frontmatter name 必须与目录名一致")
                self.assertRegex(skill.name, NAME)
                description = meta.get("description")
                self.assertIsInstance(description, str)
                self.assertTrue(0 < len(description) <= MAX_DESCRIPTION, f"description 长度 {len(description)}")
                self.assertTrue(any((skill / "tests").glob("test_*.py")), "缺少可在 Skill 目录内独立运行的 tests/")
                self.assertIsNotNone(config.category_for_entry(skill.name),
                                     "未在 configs/sn-experience.yaml 登记为主入口或专项 Skill")
                for source in skill.rglob("*.py"):
                    self.assertIsNone(IMPORTS_ENGINE.search(source.read_text(encoding="utf-8")),
                                      f"{source.relative_to(skill)} 依赖了 sn_experience")


if __name__ == "__main__":
    unittest.main()
