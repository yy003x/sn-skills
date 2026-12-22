from __future__ import annotations

import copy
import dataclasses
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from sn_experience import cli, contracts, identity, paths

EXAMPLES = Path(contracts.__file__).resolve().parent / "conf" / "examples"


def _example(name: str) -> dict:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


class SchemaContractTest(unittest.TestCase):
    """契约 v2：工作区取代仓库身份；可写范围只有 personal / workspace；v1 方法元数据仍可读。"""

    def setUp(self) -> None:
        self.batch = _example("evidence-batch.v2.claude.json")
        self.plan = _example("proposal-plan.v2.json")

    def test_direct_user_requires_user_role_and_attestation(self) -> None:
        batch = copy.deepcopy(self.batch)
        batch["records"][0]["attestation"] = "none"
        self.assertTrue(contracts.schema_errors("evidence-batch", batch))
        batch = copy.deepcopy(self.batch)
        batch["records"][1]["kind"] = "direct-user"
        batch["records"][1]["attestation"] = "hook-hash"
        self.assertTrue(contracts.schema_errors("evidence-batch", batch))

    def test_tool_observation_requires_tool(self) -> None:
        batch = copy.deepcopy(self.batch)
        del batch["records"][2]["tool"]
        self.assertTrue(contracts.schema_errors("evidence-batch", batch))

    def test_unknown_host_and_fields_rejected(self) -> None:
        batch = copy.deepcopy(self.batch)
        batch["host"] = "cursor"
        self.assertTrue(contracts.schema_errors("evidence-batch", batch))
        batch = copy.deepcopy(self.batch)
        batch["transcript"] = "raw"
        self.assertTrue(contracts.schema_errors("evidence-batch", batch))

    def test_deferred_plan_cannot_carry_changes(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["deferred"] = True
        self.assertTrue(contracts.schema_errors("proposal-plan", plan))

    def test_plan_cannot_edit_skill_body(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["changes"].append({"kind": "skill", "name": "wb-work", "body": "x", "evidence": ["msg-1"]})
        self.assertTrue(contracts.schema_errors("proposal-plan", plan))

    def test_method_change_needs_exactly_topic_or_path(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["changes"][1]["path"] = "engineering/scoped-test-after-change.md"
        self.assertTrue(contracts.schema_errors("proposal-plan", plan))
        del plan["changes"][1]["topic"]
        self.assertEqual(contracts.schema_errors("proposal-plan", plan), [])

    def test_basis_files_reject_absolute_and_parent_paths(self) -> None:
        for bad in ("/etc/passwd", "../secret", "a/../../b"):
            plan = copy.deepcopy(self.plan)
            plan["changes"][1]["method"]["basisFiles"] = [bad]
            self.assertTrue(contracts.schema_errors("proposal-plan", plan), bad)

    def test_semantics_reject_unknown_evidence(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["changes"][0]["evidence"] = ["msg-404"]
        errors = contracts.validate_proposal_semantics(plan, self.batch)
        self.assertTrue(any("不存在的证据" in error for error in errors))

    def test_only_current_schemas_registered(self) -> None:
        self.assertEqual(sorted(contracts.SCHEMAS), ["evidence-batch", "hook-event", "method", "method.v1",
                                                     "proposal-plan", "workspace", "write-receipt"])
        for name in ("evidence-batch", "proposal-plan", "write-receipt"):
            self.assertIn(".v2.", contracts.SCHEMAS[name])

    def _metadata(self, **overrides: object) -> dict:
        base = {"schema_version": "MethodMetadata/v2", "category": "engineering", "topic": "x",
                "scope": "personal", "workspace": None, "basis": [], "body_hash": "a" * 64,
                "recorded_at": "2026-12-21T00:00:00Z", "sources": [{"host": "claude", "session_id": "s"}]}
        base.update(overrides)
        return base

    def test_examples_are_valid(self) -> None:
        self.assertEqual(contracts.schema_errors("evidence-batch", self.batch), [])
        self.assertEqual(contracts.schema_errors("proposal-plan", self.plan), [])
        self.assertEqual(contracts.validate_proposal_semantics(self.plan, self.batch), [])

    def test_batch_requires_workspace_not_repo(self) -> None:
        batch = copy.deepcopy(self.batch)
        del batch["workspace"]
        self.assertTrue(contracts.schema_errors("evidence-batch", batch))
        batch["repo"] = {"key": "example-repo-0123456789ab", "name": "example-repo", "source": "git-remote"}
        self.assertTrue(contracts.schema_errors("evidence-batch", batch))
        batch = copy.deepcopy(self.batch)
        batch["workspace"]["key"] = "Bad Key"
        self.assertTrue(contracts.schema_errors("evidence-batch", batch))

    def test_plan_scopes_are_personal_or_workspace_only(self) -> None:
        for index, scope in ((0, "global"), (1, "repo"), (1, "public")):
            with self.subTest(scope=scope):
                plan = copy.deepcopy(self.plan)
                plan["changes"][index]["scope"] = scope
                self.assertTrue(contracts.schema_errors("proposal-plan", plan))
        plan = copy.deepcopy(self.plan)
        plan["changes"][0]["scope"] = "workspace"  # user 记忆只属于个人范围
        self.assertTrue(contracts.schema_errors("proposal-plan", plan))

    def test_semantics_basis_only_for_workspace_and_user_needs_strong_input(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["changes"][1]["scope"] = "personal"
        errors = contracts.validate_proposal_semantics(plan, self.batch)
        self.assertTrue(any("basisFiles" in e for e in errors))
        batch = copy.deepcopy(self.batch)
        batch["records"][0]["attestation"] = "host-log"
        errors = contracts.validate_proposal_semantics(self.plan, batch)
        self.assertTrue(any("user 记忆" in e for e in errors))
        v1_batch = dict(self.batch, schema_version="EvidenceBatch/v1")
        self.assertTrue(contracts.validate_proposal_semantics(self.plan, v1_batch))

    def test_method_metadata_v2_scopes(self) -> None:
        ws = {"key": "example-repo-0123456789ab", "name": "example-repo"}
        good = [self._metadata(), self._metadata(scope="public"),
                self._metadata(scope="workspace", workspace=ws, basis=[{"path": "src/app.py", "hash": "b" * 64}])]
        for value in good:
            self.assertEqual(contracts.definition_errors("method", "metadata", value), [], value)
        bad = [self._metadata(scope="workspace"),                               # 缺 workspace
               self._metadata(scope="personal", workspace=ws),                  # personal 不带工作区
               self._metadata(basis=[{"path": "a", "hash": "b" * 64}]),          # personal 不绑依据文件
               self._metadata(scope="global"), self._metadata(scope="repo"),
               self._metadata(schema_version="MethodMetadata/v1")]
        for value in bad:
            self.assertTrue(contracts.definition_errors("method", "metadata", value), value)

    def test_method_v1_metadata_still_readable_and_self_contained(self) -> None:
        legacy = {"schema_version": "MethodMetadata/v1", "category": "engineering", "topic": "x", "scope": "global",
                  "repo": None, "basis": [], "body_hash": "a" * 64, "recorded_at": "2026-12-18T00:00:00Z",
                  "sources": [{"host": "import", "session_id": "hermes:x"}]}
        self.assertEqual(contracts.definition_errors("method.v1", "metadata", legacy), [])
        self.assertTrue(contracts.definition_errors("method", "metadata", legacy))  # 新写入不接受 v1
        self.assertFalse((contracts.SCHEMA_DIR / "evidence-batch.v1.schema.json").exists())

    def test_write_receipt_v2(self) -> None:
        receipt = {
            "schema_version": "WriteReceipt/v2", "id": "rcpt_0001abcd", "status": "complete",
            "created_at": "2026-12-21T00:00:00Z", "updated_at": "2026-12-21T00:00:01Z",
            "source": {"host": "codex", "session_id": "s1", "cursor_to": "c1", "workspace_key": "x-0123456789ab"},
            "model": {"transport": "external-command", "model": "m"},
            "units": [{"target": "memory:personal:memory", "status": "synced", "expected_hash": "missing",
                       "result_hash": "c" * 64}],
        }
        self.assertEqual(contracts.schema_errors("write-receipt", receipt), [])
        for mutate in (lambda r: r["model"].update(transport="sn-model"),
                       lambda r: r["source"].update(repo_key="x"),
                       lambda r: r.update(schema_version="WriteReceipt/v1")):
            bad = copy.deepcopy(receipt)
            mutate(bad)
            self.assertTrue(contracts.schema_errors("write-receipt", bad))

    def test_workspace_v1(self) -> None:
        value = {
            "schema_version": "Workspace/v1", "key": "example-repo-0123456789ab", "name": "example-repo",
            "path": "/work/example-repo", "created_at": "2026-12-21T00:00:00Z", "last_seen_at": "2026-12-21T01:00:00Z",
            "sessions": 2, "hosts": {"claude": "2026-12-21T01:00:00Z"},
            "repos": [{"root": ".", "remote": "git.example.com/team/example-repo", "common_dir": "/work/example-repo/.git",
                       "worktree": False, "last_seen_at": "2026-12-21T01:00:00Z"}],
            "migrated_from": ["example-repo-ba9876543210"],
        }
        self.assertEqual(contracts.schema_errors("workspace", value), [])
        for mutate in (lambda v: v["hosts"].update(cursor="2026-12-21T00:00:00Z"),
                       lambda v: v.update(parent="x"),
                       lambda v: v["repos"][0].pop("worktree"),
                       lambda v: v.update(sessions=-1)):
            bad = copy.deepcopy(value)
            mutate(bad)
            self.assertTrue(contracts.schema_errors("workspace", bad))

    def test_hook_event_v1_per_event_data(self) -> None:
        base = {"schema_version": "HookEvent/v1", "ts": "2026-12-21T00:00:00Z", "host": "pi", "session_id": "s1",
                "cwd": "/work/example-repo", "workspace_key": "example-repo-0123456789ab", "child": False}
        good = {
            "session-start": {"source": "startup"},
            "user-prompt": {"text": "跑一下定向测试", "truncated": False, "sha256": "d" * 64,
                            "attestation": "host-extension", "source": "interactive"},
            "post-tool": {"tool": "edit", "paths": ["src/app.py"], "command": None, "is_error": False, "write": True},
            "stop": {"reply_head": "定向测试通过。"},
            "session-end": {"reason": "quit"},
        }
        for event, data in good.items():
            self.assertEqual(contracts.schema_errors("hook-event", {**base, "event": event, "data": data}), [], event)
        bad = [
            ("user-prompt", {"text": "x", "truncated": False, "attestation": "hook-hash"}),       # 缺哈希
            ("user-prompt", {"text": "x" * 8001, "truncated": False, "sha256": "d" * 64, "attestation": "hook-hash"}),
            ("user-prompt", {"text": "x", "truncated": False, "sha256": "d" * 64, "attestation": "none"}),
            ("post-tool", {"tool": "edit", "paths": [f"f{i}" for i in range(9)], "is_error": False}),
            ("stop", {"reply_head": "x", "transcript": "全文"}),
            ("compact", {}),
        ]
        for event, data in bad:
            self.assertTrue(contracts.schema_errors("hook-event", {**base, "event": event, "data": data}), event)


class ConfigContractTest(unittest.TestCase):
    def test_repo_config_loads_v2_per_d10(self) -> None:
        config = contracts.load_config()
        self.assertEqual(tuple(config.categories), contracts.CATEGORIES)
        self.assertEqual(config.category_for_hermes("hermes-engineering"), "engineering")
        # D10：文档、运行两类归 wb-work；治理类不设 Skill
        self.assertEqual({c: config.home_of(c) for c in ("documentation", "operations", "engineering")},
                         {"documentation": "wb-work", "operations": "wb-work", "engineering": "wb-work"})
        self.assertIsNone(config.home_of("governance"))
        self.assertEqual(config.categories_for_skill("wb-git"), ("operations",))
        self.assertEqual(config.categories_for_skill("wb-work"), ("engineering", "documentation", "operations"))
        homes = {c.home for c in config.categories.values()} | set(config.skills)
        self.assertFalse(homes & {"wb-docs", "wb-ops", "sn-learning"})
        self.assertEqual(config.public_method_dir("wb-git"),
                         contracts.REPO_ROOT / "skills" / "wb-git" / "references" / "methods")
        self.assertEqual(contracts.config_problems(config), [])

    def test_config_rejects_invalid_v2(self) -> None:
        raw = contracts.CONFIG_PATH.read_text(encoding="utf-8")
        cases = {
            "旧版本": raw.replace("schema_version: 2", "schema_version: 1"),
            "home 未登记": raw.replace("home: wb-research", "home: wb-docs"),
            "home 不含该类": raw.replace("wb-research: [research]", "wb-research: [planning]"),
            "未知类别": raw.replace("wb-git: [operations]", "wb-git: [deploy]"),
            "v1 字段残留": raw.replace("home: wb-plan", "home: wb-plan\n    entry_status: active"),
            "缺少 home": raw.replace("    home: null\n", ""),
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.yaml"
            for name, text in cases.items():
                with self.subTest(name):
                    self.assertNotEqual(text, raw)
                    path.write_text(text, encoding="utf-8")
                    with self.assertRaises(contracts.ContractError):
                        contracts.load_config(path)

    def test_config_problems_detect_unregistered_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = contracts.load_config()
            for name in [*config.skills, "wb-extra"]:
                (root / name).mkdir()
                (root / name / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")
            config = dataclasses.replace(config, skills_root=root)
            problems = contracts.config_problems(config)
            self.assertEqual(len(problems), 1)
            self.assertIn("wb-extra", problems[0])


class DataPathTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.original = os.environ.get(paths.ENV_HOME)
        os.environ[paths.ENV_HOME] = self.tmp.name

    def tearDown(self) -> None:
        if self.original is None:
            os.environ.pop(paths.ENV_HOME, None)
        else:
            os.environ[paths.ENV_HOME] = self.original
        self.tmp.cleanup()

    def test_env_override_and_ensure(self) -> None:
        data = paths.data_paths()
        self.assertEqual(data.root, Path(self.tmp.name))
        self.assertEqual(set(data.missing()), set(paths.LAYOUT))
        self.assertEqual(set(data.ensure()), set(paths.LAYOUT))
        self.assertEqual(data.missing(), [])
        self.assertEqual(oct(data.inbox.stat().st_mode & 0o777), "0o700")

    def test_data_root_ignores_other_projects_env(self) -> None:
        """最底层仓库：数据目录只由 SN_EXPERIENCE_HOME 或本项目配置决定，不跟随 sn-runtime 的 SN_CLI_HOME。"""
        saved = {name: os.environ.get(name) for name in (paths.ENV_HOME, "SN_CLI_HOME")}
        try:
            os.environ.pop(paths.ENV_HOME, None)
            os.environ["SN_CLI_HOME"] = self.tmp.name
            config = contracts.load_config()
            expected = Path(config.data_root).expanduser() / paths.EXPERIENCE_DIR
            self.assertEqual(paths.data_paths(config).root, expected)
        finally:
            for name, value in saved.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value

    def test_init_preview_does_not_write(self) -> None:
        self.assertEqual(cli.main(["init"]), 0)
        self.assertEqual(list(Path(self.tmp.name).iterdir()), [])

    def test_segments_and_workspace_keys_reject_traversal(self) -> None:
        data = paths.data_paths()
        for bad in ("..", "a/b", "", "Repo-0123456789ab", "x-0123456789ab/../y-0123456789ab"):
            with self.assertRaises(ValueError):
                data.workspace_dir(bad)
        for bad in ("..", "a/b", ""):
            with self.assertRaises(ValueError):
                data.personal_methods(bad)
        with self.assertRaises(ValueError):
            data.memory_file("workspace", "user", "x-0123456789ab")  # user 记忆只属于个人范围

    def test_v2_layout_and_legacy_dirs(self) -> None:
        data = paths.data_paths()
        self.assertNotIn("methods/staging", paths.LAYOUT)
        self.assertEqual(data.index_db.name, "experience-v2.db")
        self.assertEqual(data.memory_file("workspace", "memory", "x-0123456789ab"),
                         data.root / "workspaces" / "x-0123456789ab" / "memory.md")
        self.assertEqual(data.legacy(), [])
        (data.root / "methods" / "staging").mkdir(parents=True)
        self.assertEqual(data.legacy(), ["methods/staging"])


class IdentityTest(unittest.TestCase):
    def test_normalize_remote_forms_converge(self) -> None:
        forms = [
            "git@gitlab.example.com:team/repo.git",
            "https://user:token@GitLab.example.com/team/repo.git",
            "ssh://git@gitlab.example.com:2222/team/repo",
            "https://gitlab.example.com/team/repo/",
        ]
        self.assertEqual({identity.normalize_remote(item) for item in forms}, {"gitlab.example.com/team/repo"})
        self.assertIsNone(identity.normalize_remote(""))

    def test_worktrees_share_remote_identity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main"
            main.mkdir()
            run = lambda *args, cwd=main: subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)  # noqa: E731
            run("init", "-q")
            run("remote", "add", "origin", "git@gitlab.example.com:team/Repo.git")
            run("-c", "user.email=t@example.com", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "init")
            run("worktree", "add", "-q", str(Path(tmp) / "wt"))
            a = identity.resolve_repo(main)
            b = identity.resolve_repo(Path(tmp) / "wt")
            self.assertEqual(a, b)
            self.assertEqual(a["source"], "git-remote")
            self.assertNotIn("token", json.dumps(a))
            self.assertEqual(contracts.definition_errors("method.v1", "repo_identity", a), [])

    def test_plain_directory_uses_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = identity.resolve_repo(tmp)
            self.assertEqual(result["source"], "path")
            self.assertRegex(result["key"], r"-[a-f0-9]{12}$")


if __name__ == "__main__":
    unittest.main()
