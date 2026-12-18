"""仓库身份：跨宿主、跨 worktree、跨本机路径稳定的经验隔离键。

优先使用规范化的 Git origin 远端，其次 Git 共同目录，最后规范路径。与 sn project scope
是两个概念：经验按代码仓库隔离，sn project 是 sn-workbench 的业务范围。
"""
from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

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


def _slug(value: str) -> str:
    slug = _SLUG.sub("-", value.lower()).strip("-.") or "repo"
    return slug[:80].rstrip("-.") or "repo"


def _key(name: str, identity: str) -> str:
    return f"{_slug(name)}-{hashlib.sha256(identity.encode('utf-8')).hexdigest()[:12]}"


def _git(cwd: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=5, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 and result.stdout.strip() else None


def resolve_repo(cwd: str | Path) -> dict[str, object]:
    """返回符合 EvidenceBatch/v1#/$defs/repo_identity 的字典。"""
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
    """方法依据文件的相对根：Git 工作树顶层；非 Git 目录返回 None。"""
    path = Path(cwd).expanduser()
    if not path.is_dir():
        return None
    top = _git(path, "rev-parse", "--show-toplevel")
    return Path(top).resolve() if top else None
