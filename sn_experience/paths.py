"""sn-experience 用户级数据目录（默认 ~/.sn/experience），不进 Git。

全局方法属于 Skill Source（进 Git），由 contracts.ExperienceConfig 的类别入口决定位置；
其余数据——仓库方法、记忆、证据队列、检索库、回执、游标与锁——统一位于本目录。
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from sn_experience.contracts import ExperienceConfig, load_config

ENV_HOME = "SN_EXPERIENCE_HOME"
ENV_SN_HOME = "SN_CLI_HOME"
MEMORY_FILES = {"user": "user.md", "memory": "memory.md", "failure": "failures.md"}
EXPERIENCE_DIR = "experience"
LAYOUT = (
    "memory/global",
    "memory/repos",
    "methods/repos",
    "methods/staging",
    "inbox",
    "receipts",
    "state",
    "index",
    "locks",
    "archive",
)


@dataclass(frozen=True)
class DataPaths:
    root: Path

    @property
    def global_memory(self) -> Path:
        return self.root / "memory" / "global"

    def memory_file(self, scope: str, target: str, repo_key: str | None = None) -> Path:
        """global: user.md / memory.md / failures.md；repo: memory.md / failures.md。"""
        if target not in MEMORY_FILES or (scope == "repo" and target == "user"):
            raise ValueError(f"无效的记忆目标：{scope}/{target}")
        if scope == "global":
            return self.global_memory / MEMORY_FILES[target]
        if scope == "repo" and repo_key:
            return self.repo_memory(repo_key) / MEMORY_FILES[target]
        raise ValueError(f"repo 记忆需要仓库 key：{scope}/{target}")

    def repo_memory(self, repo_key: str) -> Path:
        return self.root / "memory" / "repos" / _segment(repo_key)

    def repo_methods(self, repo_key: str, category: str) -> Path:
        return self.root / "methods" / "repos" / _segment(repo_key) / _segment(category)

    def staging_methods(self, category: str) -> Path:
        """planned 入口尚无 Source 时的全局方法暂存区。"""
        return self.root / "methods" / "staging" / _segment(category)

    @property
    def inbox(self) -> Path:
        return self.root / "inbox"

    @property
    def receipts(self) -> Path:
        return self.root / "receipts"

    @property
    def state(self) -> Path:
        return self.root / "state"

    @property
    def index_db(self) -> Path:
        return self.root / "index" / "experience.db"

    @property
    def archive(self) -> Path:
        """迁移快照等只读归档。"""
        return self.root / "archive"

    @property
    def locks(self) -> Path:
        return self.root / "locks"

    @property
    def private_terms(self) -> Path:
        """本机私有词表（内网域名、人名等），用于公开发布检查；只在本机，不进 Git。"""
        return self.root / "private-terms.txt"

    def missing(self) -> list[str]:
        return [rel for rel in LAYOUT if not (self.root / rel).is_dir()]

    def ensure(self) -> list[str]:
        """创建缺失目录（权限 0700），返回本次新建的相对路径。"""
        created = self.missing()
        for rel in created:
            make_dir(self.root / rel)
        return created

    def contains(self, path: Path) -> bool:
        return path.resolve().is_relative_to(self.root.resolve())


def make_dir(path: Path, mode: int = 0o700) -> Path:
    """本 app 唯一的建目录入口：用户级数据目录与 Skill Source 的方法目录都经由这里创建。"""
    path.mkdir(mode=mode, parents=True, exist_ok=True)
    return path


def _segment(value: str) -> str:
    if not value or "/" in value or "\\" in value or value in {".", ".."}:
        raise ValueError(f"无效的路径段：{value!r}")
    return value


def data_paths(config: ExperienceConfig | None = None) -> DataPaths:
    """SN_EXPERIENCE_HOME 直接指定数据目录；否则为 ${SN_CLI_HOME:-<data_root>}/experience。

    ~/.sn 归 sn-runtime 所有，其中 experience/ 子目录登记为本项目 owner，sn-runtime 不读写。
    """
    explicit = os.environ.get(ENV_HOME)
    if explicit:
        root = Path(explicit).expanduser()
    else:
        base = os.environ.get(ENV_SN_HOME) or (config or load_config()).data_root
        root = Path(base).expanduser() / EXPERIENCE_DIR
    if not root.is_absolute():
        raise ValueError(f"数据目录必须是绝对路径或 ~ 开头：{root}")
    return DataPaths(root)


def global_method_dir(config: ExperienceConfig, category: str) -> Path:
    """全局方法落点：active 入口写 Skill Source（进 Git），planned 入口写用户级暂存区。"""
    item = config.categories[category]
    if item.entry_status == "active":
        return item.source / "references" / config.global_methods_dir
    return data_paths(config).staging_methods(category)
