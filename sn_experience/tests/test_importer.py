from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sn_experience import contracts, importer, paths


def _ref(meta: dict | None, title: str) -> str:
    head = f"<!-- hermes-method {json.dumps(meta, ensure_ascii=False)} -->\n" if meta else ""
    return f"{head}# {title}\n\n{title}的说明。\n\n## When to Use\n需要时。\n"


class ImporterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        env = mock.patch.dict(os.environ, {paths.ENV_HOME: str(base / "data")})
        env.start()
        self.addCleanup(env.stop)
        temp_rule = mock.patch.object(importer, "_TEMP_ROOTS", ())  # 测试仓库本身位于系统临时目录
        temp_rule.start()
        self.addCleanup(temp_rule.stop)
        config = contracts.load_config()
        self.config = dataclasses.replace(config, categories={
            cid: dataclasses.replace(c, source=base / "skills" / c.entry) for cid, c in config.categories.items()})
        # 同一远端的两个 clone，应合并成一个仓库 key
        self.clones = []
        for name in ("app", "app-copy"):
            repo = base / "code" / name
            repo.mkdir(parents=True)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "remote", "add", "origin", "git@git.corp.example:team/app.git"], cwd=repo, check=True)
            self.clones.append(repo)
        self.home = base / "hermes"
        skills = self.home / "skills"
        files = {
            "hermes-engineering/references/scoped-change-validation.md": _ref(None, "受限修改与分层验证"),
            "hermes-engineering/references/scoped-change-checks.md": _ref(None, "受限修改与分层验证检查"),
            "hermes-engineering/references/settled-maintenance-and-model-budgets.md": _ref(None, "维护预算"),
            "hermes-engineering/references/private-host.md": _ref(None, "见 git.corp.example/team/app 的说明"),
            "hermes-operations/references/safe-restart.md": _ref(None, "安全重启"),
            "hermes-governance/references/classification.md": _ref(None, "分类"),
        }
        for index, clone in enumerate(self.clones):
            root = str((clone / ".git").resolve())
            key = importer.hermes_key(root)
            meta = {"version": 1, "title": f"项目方法{index}", "description": "d", "scope": "project",
                    "project": {"name": clone.name, "key": key, "root": root}, "basis": [], "bodyHash": "0" * 64,
                    "recordedAt": "2026-11-01T00:00:00Z"}
            files[f"hermes-engineering/references/projects/{key}/method-{index}.md"] = _ref(meta, f"项目方法{index}")
        files["hermes-investigation/references/projects/gone-0123456789ab/x.md"] = _ref(None, "已删除仓库")
        for rel, text in files.items():
            (skills / rel).parent.mkdir(parents=True, exist_ok=True)
            (skills / rel).write_text(text, encoding="utf-8")
        (self.home / "memory" / "global").mkdir(parents=True)
        (self.home / "memory" / "global" / "USER.md").write_text("a <!-- created=x, last=x -->\n§\nb\n", encoding="utf-8")

    def test_hermes_key_matches_legacy_algorithm(self) -> None:
        self.assertEqual(importer.hermes_key("/Users/u/mycode/prd-split-agent/.git")[:16], "prd-split-agent-")
        self.assertRegex(importer.hermes_key("/x/a b"), r"^a-b-[0-9a-f]{12}$")

    def test_plan_routes_every_reference(self) -> None:
        result = importer.plan(self.config, paths.data_paths(self.config), self.home)
        rows = {Path(r["source"]).name: r for r in result["references"]}
        self.assertEqual(rows["scoped-change-validation.md"]["target"], "git:wb-work/scoped-change-validation.md")
        self.assertEqual(rows["safe-restart.md"]["target"], "staging:operations/safe-restart.md")
        self.assertEqual(rows["classification.md"]["action"], "design-doc")
        self.assertEqual(rows["settled-maintenance-and-model-budgets.md"]["action"], "design-doc")
        self.assertEqual(rows["private-host.md"]["action"], "decide")
        self.assertEqual(rows["x.md"]["action"], "archive")
        # 两个 clone 合并为同一新 key
        self.assertEqual(rows["method-0.md"]["repo_key"], rows["method-1.md"]["repo_key"])
        self.assertEqual(result["summary"]["private_hosts"], ["git.corp.example"])
        self.assertIn(["hermes-engineering/references/scoped-change-checks.md",
                       "hermes-engineering/references/scoped-change-validation.md"],
                      [sorted(c) for c in result["clusters"]])
        self.assertEqual(result["memory"][0]["entries"], 2)
        self.assertIn("## 合并组", importer.render_markdown(result))


if __name__ == "__main__":
    unittest.main()
