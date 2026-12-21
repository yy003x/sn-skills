from __future__ import annotations

import copy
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
    def setUp(self) -> None:
        self.batch = _example("evidence-batch.claude.json")
        self.plan = _example("proposal-plan.json")

    def test_examples_are_valid(self) -> None:
        self.assertEqual(contracts.schema_errors("evidence-batch", self.batch), [])
        self.assertEqual(contracts.schema_errors("proposal-plan", self.plan), [])
        self.assertEqual(contracts.validate_proposal_semantics(self.plan, self.batch), [])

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

    def test_user_memory_needs_strong_direct_evidence(self) -> None:
        batch = copy.deepcopy(self.batch)
        batch["records"][0]["attestation"] = "host-log"
        self.assertEqual(contracts.schema_errors("evidence-batch", batch), [])
        errors = contracts.validate_proposal_semantics(self.plan, batch)
        self.assertTrue(any("user 记忆" in error for error in errors))

    def test_user_memory_must_be_global(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["changes"][0]["scope"] = "repo"
        self.assertTrue(contracts.schema_errors("proposal-plan", plan))

    def test_semantics_reject_unknown_evidence_and_global_basis(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["changes"][0]["evidence"] = ["msg-404"]
        plan["changes"][1]["scope"] = "global"
        errors = contracts.validate_proposal_semantics(plan, self.batch)
        self.assertTrue(any("不存在的证据" in error for error in errors))
        self.assertTrue(any("basisFiles" in error for error in errors))

    def test_repo_scope_needs_repo_identity(self) -> None:
        batch = copy.deepcopy(self.batch)
        batch["repo"] = {"key": "none-0123456789ab", "name": "none", "source": "none", "remote": None}
        errors = contracts.validate_proposal_semantics(self.plan, batch)
        self.assertTrue(any("仓库身份" in error for error in errors))

    def test_method_metadata_scope_rules(self) -> None:
        def errors(value: dict) -> list[str]:
            return contracts.definition_errors("method", "metadata", value)

        good = {
            "schema_version": "MethodMetadata/v1", "category": "engineering", "topic": "scoped-test",
            "scope": "global", "repo": None, "basis": [], "body_hash": "a" * 64,
            "recorded_at": "2026-12-18T09:00:00Z", "sources": [{"host": "claude", "session_id": "s1"}],
        }
        self.assertEqual(errors(good), [])
        bad = dict(good, basis=[{"path": "a.py", "hash": "b" * 64}])
        self.assertTrue(errors(bad))
        bad = dict(good, scope="repo")
        self.assertTrue(errors(bad))

    def test_receipt_schema(self) -> None:
        receipt = {
            "schema_version": "WriteReceipt/v1", "id": "rcpt_0001abcd", "status": "needs-sync",
            "created_at": "2026-12-18T09:00:00Z", "updated_at": "2026-12-18T09:00:01Z",
            "source": {"host": "pi", "session_id": "s1", "cursor_to": "e9", "repo_key": None},
            "model": {"transport": "host", "model": "example", "input_tokens": None, "output_tokens": 10},
            "units": [{"target": "memory:global:user", "status": "published", "expected_hash": "missing", "result_hash": "c" * 64}],
        }
        self.assertEqual(contracts.schema_errors("write-receipt", receipt), [])
        receipt["status"] = "done"
        self.assertTrue(contracts.schema_errors("write-receipt", receipt))


class ConfigContractTest(unittest.TestCase):
    def test_repo_config_loads_and_maps_hermes(self) -> None:
        config = contracts.load_config()
        self.assertEqual(tuple(config.categories), contracts.CATEGORIES)
        self.assertEqual(config.category_for_hermes("hermes-engineering"), "engineering")
        self.assertEqual(config.category_for_entry("wb-git"), "operations")
        self.assertEqual(config.category_for_entry("wb-repo"), "investigation")
        self.assertEqual(contracts.config_problems(config), [])

    def test_config_rejects_reused_entry_and_bad_specialist(self) -> None:
        raw = contracts.CONFIG_PATH.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.yaml"
            path.write_text(raw.replace("entry: wb-research", "entry: wb-plan"), encoding="utf-8")
            with self.assertRaises(contracts.ContractError):
                contracts.load_config(path)
            path.write_text(raw.replace("wb-git: operations", "wb-git: deploy"), encoding="utf-8")
            with self.assertRaises(contracts.ContractError):
                contracts.load_config(path)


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

    def test_segments_reject_traversal(self) -> None:
        data = paths.data_paths()
        for bad in ("..", "a/b", ""):
            with self.assertRaises(ValueError):
                data.repo_memory(bad)

    def test_global_methods_follow_entry_status(self) -> None:
        config = contracts.load_config()
        self.assertEqual(paths.global_method_dir(config, "engineering"),
                         config.categories["engineering"].source / "references" / "methods")
        self.assertEqual(paths.global_method_dir(config, "operations"),
                         Path(self.tmp.name) / "methods" / "staging" / "operations")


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
            batch = _example("evidence-batch.claude.json")
            batch["repo"] = a
            self.assertEqual(contracts.schema_errors("evidence-batch", batch), [])

    def test_plain_directory_uses_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = identity.resolve_repo(tmp)
            self.assertEqual(result["source"], "path")
            self.assertRegex(result["key"], r"-[a-f0-9]{12}$")


if __name__ == "__main__":
    unittest.main()
