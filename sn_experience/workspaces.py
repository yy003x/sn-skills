"""工作区信息：数据目录 workspaces/<key>/workspace.json（Workspace/v1）。

记录工作区的物理路径、使用时间、累计会话数、用过的宿主，以及会话中见过的 Git 仓库与 worktree（PD2）。
写入在文件锁内读-改-写，原子落盘并按 schema 校验；重复调用是幂等的（除 new_session 计数外）。
"""
from __future__ import annotations

import fcntl
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from sn_experience import contracts, identity
from sn_experience.paths import DataPaths, make_dir
from sn_experience.store import DATA_FILE_MODE, atomic_write, now_iso

SCHEMA_VERSION = "Workspace/v1"
MAX_REPOS = 50


def load(data: DataPaths, key: str) -> dict[str, Any] | None:
    path = data.workspace_file(key)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def repo_entry(workspace_path: str, repo: dict[str, Any], seen_at: str) -> dict[str, Any]:
    """仓库顶层在工作区内时记相对路径（工作区根为 .），否则记绝对路径。"""
    root = str(repo["root"])
    base = workspace_path.rstrip("/") or "/"
    if root == base:
        shown = "."
    elif root.startswith(base.rstrip("/") + "/"):
        shown = os.path.relpath(root, base)
    else:
        shown = root
    return {"root": shown, "remote": repo["remote"], "common_dir": repo["common_dir"],
            "worktree": bool(repo["worktree"]), "last_seen_at": seen_at}


def _repos_for(workspace_path: str, paths: Iterable[str | Path], seen_at: str) -> list[dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    checked: set[Path] = set()
    for item in paths:
        path = Path(item).expanduser()
        if not path.is_absolute():
            path = Path(workspace_path) / path
        directory = path if path.is_dir() else path.parent
        if directory in checked or not directory.is_dir():
            continue
        checked.add(directory)
        info = identity.git_repo(directory)
        if info:
            entry = repo_entry(workspace_path, info, seen_at)
            found[entry["root"]] = entry
    return list(found.values())


def merge_repos(existing: list[dict[str, Any]], new: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """每个 root 保留实际使用时间最新的整条记录，再取最近的 MAX_REPOS 项。"""
    def seen_at(row: dict[str, Any]) -> datetime:
        return datetime.fromisoformat(row["last_seen_at"])

    by_root: dict[str, dict[str, Any]] = {}
    for row in [*existing, *new]:
        root = row["root"]
        if root not in by_root or seen_at(row) >= seen_at(by_root[root]):
            by_root[root] = row
    return sorted(by_root.values(), key=lambda row: (seen_at(row), row["root"]), reverse=True)[:MAX_REPOS]


def record(data: DataPaths, workspace: dict[str, str], *, host: str | None = None, new_session: bool = False,
           repo_paths: Iterable[str | Path] = (), migrated_from: Iterable[str] = (),
           at: str | None = None) -> dict[str, Any]:
    """创建或更新 workspace.json，返回写入后的内容。

    workspace 为 identity.resolve_workspace 的结果；repo_paths 是会话中涉及的目录或文件，
    其所在 Git 仓库会合并进 repos。
    """
    identity.validate_workspace(workspace)
    key, path = workspace["key"], workspace["path"]
    target = data.workspace_file(key)
    lock = data.checked(data.locks / f"workspace-{key}.lock")
    at = at or now_iso()
    repos = _repos_for(path, repo_paths, at)
    data.ensure()  # 布局目录统一以 0700 创建，再建工作区子目录
    with open(lock, "a") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        current = load(data, key) or {
            "schema_version": SCHEMA_VERSION, "key": key, "name": workspace["name"], "path": path,
            "created_at": at, "last_seen_at": at, "sessions": 0, "hosts": {}, "repos": [], "migrated_from": [],
        }
        current["last_seen_at"] = max(current["last_seen_at"], at, key=datetime.fromisoformat)
        if new_session:
            current["sessions"] += 1
        if host:
            current["hosts"][host] = max(current["hosts"].get(host, at), at, key=datetime.fromisoformat)
        current["repos"] = merge_repos(current["repos"], repos)
        current["migrated_from"] = list(dict.fromkeys([*current["migrated_from"], *migrated_from]))
        contracts.validate("workspace", current)
        make_dir(target.parent)
        atomic_write(target, json.dumps(current, ensure_ascii=False, indent=2) + "\n", mode=DATA_FILE_MODE)
    return current
