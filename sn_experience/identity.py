"""工作区身份与 Git 仓库信息。

工作区 = 会话启动目录解析软链后的真实路径（DESIGN §3、D2）：key 为 `<目录名 slug>-<sha256(path) 前 12 位>`；
子目录与父目录是相互独立的工作区，主目录和非 Git 目录也按字面规则成为工作区。

resolve_repo 是第一期之前的仓库身份（远端 → 共同目录 → 路径），只供数据迁移把旧仓库 key 映射到工作区。
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from sn_experience.contracts import ContractError

_SCP_LIKE = re.compile(r"^(?:[^@/\s]+@)?(?P<host>[^:/\s]+):(?P<path>[^\s]+)$")
_SLUG = re.compile(r"[^a-z0-9._-]+")


def normalize_remote(url: str) -> str | None:
    """把 https/ssh/scp 形式的远端统一为 host/path（小写 host，去凭据、端口、.git）。"""
    url = url.strip()
    if not url:
        return None
    if "://" in url:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        path = parts.path
    else:
        match = _SCP_LIKE.match(url)
        if not match:
            return None
        host = match.group("host").lower()
        path = match.group("path")
    path = path.strip("/")
    if path.endswith(".git"):
        path = path[:-4]
    if not host or not path:
        return None
    return f"{host}/{path}"


def _slug(value: str, *, workspace: bool = False) -> str:
    # 工作区键必须以字母或数字开头。迁移反查旧仓库键时仍须保留前导下划线。
    slug = _SLUG.sub("-", value.lower()).lstrip("-._" if workspace else "-.")
    return slug[:80].rstrip("-.") or ("workspace" if workspace else "repo")


def _key(name: str, identity: str, *, workspace: bool = False) -> str:
    return f"{_slug(name, workspace=workspace)}-{hashlib.sha256(identity.encode('utf-8')).hexdigest()[:12]}"


def workspace_key(real_path: str) -> str:
    """由已解析的真实路径计算工作区 key（纯函数，不访问文件系统）；根目录的 slug 为 root。"""
    name = os.path.basename(real_path.rstrip("/")) if real_path != "/" else ""
    return _key(name or "root", real_path, workspace=True)


def resolve_workspace(cwd: str | Path) -> dict[str, str]:
    """返回 {key, name, path}：path 为解析软链后的真实路径；目录不存在时按字面路径计算。"""
    path = os.path.realpath(os.path.expanduser(str(cwd)))
    name = os.path.basename(path) or path
    return {"key": workspace_key(path), "name": name, "path": path}


def validate_workspace(workspace: dict[str, str]) -> None:
    """拒绝相对路径和未解析的别名，允许工作区目录已经移走。"""
    path = workspace["path"]
    if not os.path.isabs(path) or os.path.realpath(path) != path:
        raise ContractError(f"工作区路径必须是规范化的绝对物理路径：{path}")
    if workspace_key(path) != workspace["key"]:
        raise ContractError(f"工作区 key 与路径不符：{workspace['key']}")


def git_repo(cwd: str | Path) -> dict[str, object] | None:
    """cwd 所在 Git 仓库的顶层、规范化远端、共同目录与是否为附加 worktree；非 Git 目录返回 None。"""
    path = Path(cwd).expanduser()
    if not path.is_dir():
        return None
    top = _git(path, "rev-parse", "--show-toplevel")
    if not top:
        return None
    common = _git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")
    git_dir = _git(path, "rev-parse", "--path-format=absolute", "--git-dir")
    remote = _git(path, "config", "--get", "remote.origin.url")
    common_real = os.path.realpath(common) if common else None
    return {
        "root": os.path.realpath(top),
        "remote": normalize_remote(remote) if remote else None,
        "common_dir": common_real,
        # 附加 worktree 的 git-dir 是 <common>/worktrees/<name>；子模块的 git-dir 与共同目录相同
        "worktree": bool(common_real and git_dir and os.path.realpath(git_dir) != common_real),
    }


def _git(cwd: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=5, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 and result.stdout.strip() else None


def resolve_repo(cwd: str | Path) -> dict[str, object]:
    """第一期之前的仓库身份（MethodMetadata/v1 的 repo 字段），只供迁移使用。"""
    path = Path(cwd).expanduser().resolve()
    remote = _git(path, "config", "--get", "remote.origin.url")
    normalized = normalize_remote(remote) if remote else None
    if normalized:
        return {"key": _key(normalized.rsplit("/", 1)[-1], normalized), "name": normalized.rsplit("/", 1)[-1],
                "source": "git-remote", "remote": normalized}
    common = _git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if common:
        common_path = Path(common).resolve()
        top = common_path.parent if common_path.name == ".git" else common_path
        return {"key": _key(top.name, str(common_path)), "name": top.name, "source": "git-common-dir", "remote": None}
    if path == Path.home().resolve() or path == Path(path.anchor):
        return {"key": _key("none", "none"), "name": "none", "source": "none", "remote": None}
    return {"key": _key(path.name, str(path)), "name": path.name, "source": "path", "remote": None}


def source_root(cwd: str | Path) -> Path | None:
    """Git 工作树顶层；非 Git 目录返回 None（迁移时换算旧 basis 路径用）。"""
    path = Path(cwd).expanduser()
    if not path.is_dir():
        return None
    top = _git(path, "rev-parse", "--show-toplevel")
    return Path(top).resolve() if top else None
