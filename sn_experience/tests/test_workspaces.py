"""V3：工作区身份（软链、子目录、主目录、根目录、非 Git 目录）与 workspace.json 的字段和更新。"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sn_experience import contracts, identity, paths, workspaces

T0, T1, T2 = "2026-12-21T00:00:00Z", "2026-12-21T01:00:00Z", "2026-12-21T02:00:00Z"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def _repo(path: Path, remote: str | None = None, commit: bool = False) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init", "-q")
    if remote:
        _git(path, "remote", "add", "origin", remote)
    if commit:
        _git(path, "-c", "user.email=t@example.com", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "init")
    return path


class WorkspaceIdentityTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(os.path.realpath(self.tmp.name))  # macOS 的临时目录经由软链

    def test_symlink_resolves_to_same_workspace(self) -> None:
        real = self.base / "proj"
        real.mkdir()
        link = self.base / "link"
        link.symlink_to(real)
        a, b = identity.resolve_workspace(real), identity.resolve_workspace(link)
        self.assertEqual(a, b)
        self.assertEqual(a["path"], str(real))
        self.assertEqual(a["name"], "proj")
        self.assertRegex(a["key"], r"^proj-[a-f0-9]{12}$")

    def test_subdirectory_is_an_independent_workspace(self) -> None:
        parent = _repo(self.base / "proj")
        child = parent / "pkg"
        child.mkdir()
        a, b = identity.resolve_workspace(parent), identity.resolve_workspace(child)
        self.assertNotEqual(a["key"], b["key"])
        self.assertEqual(b["path"], str(child))
        # 同一 Git 仓库的子目录也不并入父目录的工作区
        self.assertEqual(identity.git_repo(child)["root"], str(parent))

    def test_home_root_and_non_git_directories_are_workspaces(self) -> None:
        home = identity.resolve_workspace("~")
        self.assertEqual(home["path"], os.path.realpath(os.path.expanduser("~")))
        self.assertEqual(home["key"], identity.workspace_key(home["path"]))
        root = identity.resolve_workspace("/")
        self.assertEqual((root["name"], root["path"]), ("/", "/"))
        self.assertRegex(root["key"], r"^root-[a-f0-9]{12}$")
        plain = self.base / "notes"
        plain.mkdir()
        self.assertIsNone(identity.git_repo(plain))
        self.assertRegex(identity.resolve_workspace(plain)["key"], r"^notes-[a-f0-9]{12}$")

    def test_key_is_a_pure_function_of_the_real_path(self) -> None:
        self.assertEqual(identity.workspace_key("/work/a"), identity.workspace_key("/work/a"))
        self.assertNotEqual(identity.workspace_key("/work/a"), identity.workspace_key("/other/a"))
        self.assertRegex(identity.workspace_key("/work/项目"), r"^workspace-[a-f0-9]{12}$")
        missing = identity.resolve_workspace(self.base / "gone")  # 目录不存在时按字面路径计算
        self.assertEqual(missing["path"], str(self.base / "gone"))

    def test_underscore_names_produce_valid_workspace_keys_without_changing_repo_keys(self) -> None:
        for name in ("_shared", "__.-shared", "___"):
            with self.subTest(name=name):
                directory = self.base / name
                directory.mkdir()
                ws = identity.resolve_workspace(directory)
                self.assertEqual(contracts.definition_errors("evidence-batch", "workspace_ref", ws), [])
                self.assertEqual(workspaces.record(paths.DataPaths(self.base / "data"), ws)["key"], ws["key"])
        self.assertRegex(identity.resolve_repo(self.base / "_shared")["key"], r"^_shared-[a-f0-9]{12}$")

    def test_git_repo_reports_remote_and_worktree(self) -> None:
        main = _repo(self.base / "main", "https://user:token@git.example.com/team/App.git", commit=True)
        _git(main, "worktree", "add", "-q", str(self.base / "wt"))
        a, b = identity.git_repo(main), identity.git_repo(self.base / "wt")
        self.assertEqual(a["remote"], "git.example.com/team/App")
        self.assertFalse(a["worktree"])
        self.assertTrue(b["worktree"])
        self.assertEqual(a["common_dir"], b["common_dir"])
        self.assertEqual(b["root"], str(self.base / "wt"))


class WorkspaceFileTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(os.path.realpath(self.tmp.name))
        env = mock.patch.dict(os.environ, {paths.ENV_HOME: str(self.base / "data")})
        env.start()
        self.addCleanup(env.stop)
        self.data = paths.data_paths()
        self.repo = _repo(self.base / "app", "git@git.example.com:team/app.git")
        (self.repo / "src").mkdir()
        (self.repo / "src" / "main.py").write_text("x\n", encoding="utf-8")
        self.ws = identity.resolve_workspace(self.repo)

    def test_record_creates_and_updates_fields(self) -> None:
        first = workspaces.record(self.data, self.ws, host="claude", new_session=True, repo_paths=[self.repo], at=T1)
        self.assertEqual(contracts.schema_errors("workspace", first), [])
        self.assertEqual(set(first), {"schema_version", "key", "name", "path", "created_at", "last_seen_at",
                                      "sessions", "hosts", "repos", "migrated_from"})
        self.assertEqual((first["sessions"], first["hosts"]), (1, {"claude": T1}))
        self.assertEqual(first["repos"], [{"root": ".", "remote": "git.example.com/team/app",
                                           "common_dir": str(self.repo / ".git"), "worktree": False,
                                           "last_seen_at": T1}])
        other = _repo(self.base / "lib")
        second = workspaces.record(self.data, self.ws, host="codex", new_session=True,
                                   repo_paths=[self.repo / "src" / "main.py", other], at=T2)
        self.assertEqual(second["sessions"], 2)
        self.assertEqual(second["hosts"], {"claude": T1, "codex": T2})
        self.assertEqual([(r["root"], r["last_seen_at"]) for r in second["repos"]],
                         [(str(other), T2), (".", T2)])  # 工作区外的仓库记绝对路径
        self.assertEqual((second["created_at"], second["last_seen_at"]), (T1, T2))
        # 较早时间的调用不回退 last_seen_at；迁移来源去重累积
        third = workspaces.record(self.data, self.ws, host="codex", repo_paths=[self.repo],
                                  migrated_from=["app-0123456789ab", "app-0123456789ab"],
                                  at="2026-12-21T08:00:00+08:00")
        self.assertEqual((third["sessions"], third["last_seen_at"]), (2, T2))
        self.assertEqual(third["hosts"], second["hosts"])
        self.assertEqual(third["repos"], second["repos"])
        self.assertEqual(third["migrated_from"], ["app-0123456789ab"])
        path = self.data.workspace_file(self.ws["key"])
        self.assertEqual(workspaces.load(self.data, self.ws["key"]), third)
        self.assertEqual(oct(path.stat().st_mode & 0o777), "0o600")
        self.assertEqual(oct(path.parent.parent.stat().st_mode & 0o777), "0o700")

    def test_nested_repo_root_is_relative_to_workspace(self) -> None:
        parent = self.base / "mono"
        nested = _repo(parent / "services" / "api")
        ws = identity.resolve_workspace(parent)  # 非 Git 父目录作为工作区
        record = workspaces.record(self.data, ws, repo_paths=[nested], at=T1)
        self.assertEqual([r["root"] for r in record["repos"]], ["services/api"])

    def test_repos_capped_by_recency(self) -> None:
        rows = [{"root": f"r{i}", "remote": None, "common_dir": None, "worktree": False,
                 "last_seen_at": f"2026-12-21T00:{i:02d}:00Z"} for i in range(60)]
        late = dict(rows[59], last_seen_at=T0, remote="git.example.com/team/old")
        kept = workspaces.merge_repos(rows[30:], [*rows[:30], late])
        self.assertEqual(len(kept), workspaces.MAX_REPOS)
        self.assertEqual(kept[0], rows[59])
        self.assertNotIn("r9", {r["root"] for r in kept})

    def test_workspace_symlink_cannot_redirect_record_outside_data(self) -> None:
        self.data.workspaces.mkdir(parents=True)
        self.data.workspace_dir(self.ws["key"]).symlink_to(self.repo)
        with self.assertRaises(contracts.ContractError):
            workspaces.record(self.data, self.ws, at=T1)
        self.assertFalse((self.repo / paths.WORKSPACE_FILE).exists())
        self.assertFalse(self.data.locks.exists())

    def test_forged_key_rejected(self) -> None:
        forged = dict(self.ws, key=identity.resolve_workspace(self.base)["key"])
        with self.assertRaises(contracts.ContractError):
            workspaces.record(self.data, forged, at=T1)
        self.assertFalse(self.data.workspaces.exists())


if __name__ == "__main__":
    unittest.main()
