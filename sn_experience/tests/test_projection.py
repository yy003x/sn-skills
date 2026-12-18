from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sn_experience import contracts, projection


class ProjectionTest(unittest.TestCase):
    def test_create_update_conflict_and_remove(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            skills = base / "skills"
            for name in ("wb-a", "wb-b"):
                (skills / name).mkdir(parents=True)
                (skills / name / "SKILL.md").write_text("x", encoding="utf-8")
            (skills / "not-a-skill").mkdir()
            root = base / "home" / ".agents" / "skills"
            root.mkdir(parents=True)
            (root / "wb-b").mkdir()                       # 用户自有目录：冲突，不覆盖
            (skills / "wb-gone").mkdir()
            (root / "wb-gone").symlink_to(skills / "wb-gone")
            (skills / "wb-gone").rmdir()                  # 本仓库投影过但源已删除
            config = contracts.load_config()
            rows = {r["skill"]: r["action"] for r in projection.plan(config, skills, [root])}
            self.assertEqual(rows, {"wb-a": "create", "wb-b": "conflict", "wb-gone": "remove"})
            projection.apply([r for r in projection.plan(config, skills, [root]) if r["action"] != "conflict"])
            self.assertEqual((root / "wb-a").resolve(), (skills / "wb-a").resolve())
            self.assertFalse((root / "wb-gone").is_symlink())
            self.assertTrue((root / "wb-b").is_dir() and not (root / "wb-b").is_symlink())
            rows = {r["skill"]: r["action"] for r in projection.plan(config, skills, [root])}
            self.assertEqual(rows, {"wb-a": "ok", "wb-b": "conflict"})

    def test_repo_config_roots(self) -> None:
        self.assertEqual(contracts.load_config().projection_roots, ("~/.agents/skills", "~/.claude/skills"))


if __name__ == "__main__":
    unittest.main()
