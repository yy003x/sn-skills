"""把 skills/<name> 以软链投影到各工具的用户级 skill 目录。

只管理指向本仓库 skills/ 的软链：已存在的其它文件、目录或外部软链一律视为冲突，不覆盖。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from sn_experience.contracts import REPO_ROOT, ExperienceConfig
from sn_experience.paths import make_dir

SKILLS_DIR = REPO_ROOT / "skills"


def skill_sources(skills_dir: Path = SKILLS_DIR) -> list[Path]:
    return sorted(p for p in skills_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())


def _owned(link: Path, skills_dir: Path) -> bool:
    return link.is_symlink() and Path(os.readlink(link)).resolve().parent == skills_dir.resolve()


def plan(config: ExperienceConfig, skills_dir: Path = SKILLS_DIR, roots: list[Path] | None = None) -> list[dict[str, Any]]:
    rows = []
    sources = skill_sources(skills_dir)
    names = {s.name for s in sources}
    for root in roots or [Path(r).expanduser() for r in config.projection_roots]:
        for source in sources:
            link = root / source.name
            if link.is_symlink() and link.resolve() == source.resolve():
                action = "ok"
            elif not link.exists() and not link.is_symlink():
                action = "create"
            elif _owned(link, skills_dir):
                action = "update"
            else:
                action = "conflict"
            rows.append({"root": str(root), "skill": source.name, "link": str(link), "target": str(source),
                         "action": action})
        # 本仓库投影过、但源已删除的软链
        if root.is_dir():
            for link in sorted(root.iterdir()):
                if link.name not in names and _owned(link, skills_dir):
                    rows.append({"root": str(root), "skill": link.name, "link": str(link), "target": None,
                                 "action": "remove"})
    return rows


def apply(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for row in rows:
        link = Path(row["link"])
        if row["action"] in {"create", "update"}:
            make_dir(link.parent, 0o755)
            if row["action"] == "update":
                link.unlink()
            link.symlink_to(row["target"], target_is_directory=True)
            row["result"] = "linked"
        elif row["action"] == "remove":
            link.unlink()
            row["result"] = "removed"
    return rows
