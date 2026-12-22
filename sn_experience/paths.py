"""sn-experience 用户级数据目录（默认 ~/.sn/experience），不进 Git。

布局（DESIGN §4、PD5）：
- memory/global/{user,memory,failures}.md      个人记忆
- methods/personal/<category>/<topic>.md        个人方法
- workspaces/<key>/workspace.json               工作区信息（Workspace/v1）
- workspaces/<key>/{memory,failures}.md         工作区记忆
- workspaces/<key>/methods/<category>/<topic>.md 工作区方法（basisFiles 相对工作区根）
- workspaces/<key>/sessions/<YYYY-MM>.md        会话记录（第一期 T6 起）
- events/<host>/<session-id>.jsonl              钩子事件（第一期 T6 起）
- inbox/ receipts/ state/ index/ locks/ archive/

公共方法属于 Skill Source（进 Git），只读；位置由 contracts.ExperienceConfig 的 Skill 登记决定，
本目录之外的路径一律不由自动流程写入。
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from sn_experience.contracts import SKILLS_DIR, ContractError, ExperienceConfig, load_config

ENV_HOME = "SN_EXPERIENCE_HOME"
MEMORY_FILES = {"user": "user.md", "memory": "memory.md", "failure": "failures.md"}
EXPERIENCE_DIR = "experience"
WORKSPACE_FILE = "workspace.json"
WORKSPACE_KEY = re.compile(r"^[a-z0-9][a-z0-9._-]{0,80}-[a-f0-9]{12}$")
LAYOUT = (
    "memory/global",
    "methods/personal",
    "workspaces",
    "events",
    "inbox",
    "receipts",
    "state",
    "index",
    "locks",
    "archive",
)
# 第一期之前的布局；由 migrate-workspaces（第一期 T4）迁走并归档，引擎不再读写
LEGACY_DIRS = ("memory/repos", "methods/repos", "methods/staging", "index/experience.db")


@dataclass(frozen=True)
class DataPaths:
    root: Path
    skills_root: Path = SKILLS_DIR

    def checked(self, path: Path) -> Path:
        """允许数据根本身经软链定位，根下各路径必须保持原有归属且不能落入 Skill Source。"""
        if not path.is_relative_to(self.root) or ".." in path.parts:
            raise ContractError(f"拒绝访问数据目录之外的路径：{path}")
        relative = path.relative_to(self.root)
        if (self.root.resolve() / relative).is_relative_to(self.skills_root.resolve()):
            raise ContractError(f"个人数据不能存放在 Skill Source 下：{path}")
        current = self.root
        for part in relative.parts:
            current /= part
            if current.is_symlink():
                raise ContractError(f"数据目录内的路径不能经软链重定向：{current}")
        return path

    @property
    def global_memory(self) -> Path:
        return self.root / "memory" / "global"

    def memory_file(self, scope: str, target: str, workspace_key: str | None = None) -> Path:
        """personal：user.md / memory.md / failures.md；workspace：memory.md / failures.md。"""
        if target not in MEMORY_FILES or (scope == "workspace" and target == "user"):
            raise ValueError(f"无效的记忆目标：{scope}/{target}")
        if scope == "personal":
            return self.checked(self.global_memory / MEMORY_FILES[target])
        if scope == "workspace" and workspace_key:
            return self._workspace_path(workspace_key, MEMORY_FILES[target])
        raise ValueError(f"工作区记忆需要工作区 key：{scope}/{target}")

    def personal_methods(self, category: str) -> Path:
        return self.checked(self.root / "methods" / "personal" / _segment(category))

    @property
    def workspaces(self) -> Path:
        return self.root / "workspaces"

    def _workspace_path(self, workspace_key: str, *parts: str) -> Path:
        if not WORKSPACE_KEY.fullmatch(workspace_key or ""):
            raise ValueError(f"无效的工作区 key：{workspace_key!r}")
        return self.checked(self.workspaces.joinpath(workspace_key, *parts))

    def workspace_dir(self, workspace_key: str) -> Path:
        return self._workspace_path(workspace_key)

    def workspace_file(self, workspace_key: str) -> Path:
        return self._workspace_path(workspace_key, WORKSPACE_FILE)

    def workspace_methods(self, workspace_key: str, category: str) -> Path:
        return self._workspace_path(workspace_key, "methods", _segment(category))

    def workspace_keys(self) -> list[str]:
        """数据目录中已有的工作区 key（目录名合法者），按名称排序。"""
        if not self.checked(self.workspaces).is_dir():
            return []
        return sorted(p.name for p in self.workspaces.iterdir()
                      if not p.is_symlink() and p.is_dir() and WORKSPACE_KEY.fullmatch(p.name))

    @property
    def events(self) -> Path:
        return self.root / "events"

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
        """v2 检索库；列结构与第一期之前的 experience.db 不同，换新文件（PD5）。"""
        return self.checked(self.root / "index" / "experience-v2.db")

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
        return [rel for rel in LAYOUT if not self.checked(self.root / rel).is_dir()]

    def legacy(self) -> list[str]:
        """仍存在的旧布局目录或文件；非空表示还没运行 migrate-workspaces。"""
        return [rel for rel in LEGACY_DIRS if (self.root / rel).exists()]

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
    """SN_EXPERIENCE_HOME 直接指定数据目录；否则为 <data_root>/experience（默认 ~/.sn/experience）。

    本项目是最底层仓库，不读取其它项目的环境变量或配置；~/.sn/experience 的位置不随任何调用方变化。
    """
    explicit = os.environ.get(ENV_HOME)
    if explicit:
        root = Path(explicit).expanduser()
    else:
        root = Path((config or load_config()).data_root).expanduser() / EXPERIENCE_DIR
    if not root.is_absolute():
        raise ValueError(f"数据目录必须是绝对路径或 ~ 开头：{root}")
    return DataPaths(root.resolve() if ".." in root.parts else root, config.skills_root if config else SKILLS_DIR)

