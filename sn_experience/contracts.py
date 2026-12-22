"""sn-experience 契约：schema 校验与经验分类配置。

schema 是宿主适配器（Pi 扩展、Claude/Codex hook、OpenCode 插件）与底层之间唯一的数据协议；
业务语义校验（如 user 记忆只接受强认定输入）在 schema 之外由 validate_proposal_semantics 完成。
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

PACKAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_DIR.parent
SCHEMA_DIR = PACKAGE_DIR / "conf" / "schemas"
CONFIG_PATH = REPO_ROOT / "configs" / "sn-experience.yaml"
SKILLS_DIR = REPO_ROOT / "skills"
# method.v1 只用于读取 Git 与迁移前数据中的 MethodMetadata/v1；新写入一律使用当前版本。
SCHEMAS = {
    "evidence-batch": "evidence-batch.v2.schema.json",
    "method": "method.v2.schema.json",
    "method.v1": "method.v1.schema.json",
    "proposal-plan": "proposal-plan.v2.schema.json",
    "write-receipt": "write-receipt.v2.schema.json",
    "workspace": "workspace.v1.schema.json",
    "hook-event": "hook-event.v1.schema.json",
}
CATEGORIES = ("planning", "research", "engineering", "investigation", "documentation", "operations", "governance")
STRONG_ATTESTATIONS = frozenset({"host-extension", "hook-hash"})


class ContractError(ValueError):
    """契约或配置校验失败。"""


@lru_cache
def _schemas() -> dict[str, dict[str, Any]]:
    return {name: json.loads((SCHEMA_DIR / file).read_text(encoding="utf-8")) for name, file in SCHEMAS.items()}


@lru_cache
def _registry() -> Registry:
    return Registry().with_resources(
        (schema["$id"], Resource.from_contents(schema)) for schema in _schemas().values()
    )


@lru_cache
def validators() -> dict[str, Draft202012Validator]:
    return {name: Draft202012Validator(schema, registry=_registry()) for name, schema in _schemas().items()}


def definition_errors(kind: str, definition: str, value: Any) -> list[str]:
    """按某个 schema 的 $defs 子定义校验，例如 method 的 metadata。"""
    schema = _schemas().get(kind)
    if schema is None or definition not in schema.get("$defs", {}):
        raise ContractError(f"未知定义：{kind}#/$defs/{definition}")
    validator = Draft202012Validator({"$ref": f"{schema['$id']}#/$defs/{definition}"}, registry=_registry())
    return [f"{error.json_path}: {error.message}" for error in validator.iter_errors(value)]


def schema_errors(kind: str, value: Any) -> list[str]:
    if kind not in SCHEMAS:
        raise ContractError(f"未知 schema：{kind}；可选 {', '.join(SCHEMAS)}")
    errors = sorted(validators()[kind].iter_errors(value), key=lambda item: list(item.absolute_path))
    return [f"{error.json_path}: {error.message}" for error in errors]


def validate(kind: str, value: Any) -> Any:
    errors = schema_errors(kind, value)
    if errors:
        raise ContractError(f"{kind} 契约校验失败：{errors[0]}")
    return value


def validate_proposal_semantics(plan: dict[str, Any], batch: dict[str, Any]) -> list[str]:
    """校验提案与证据批次之间的引用和授权关系；返回错误列表，空表示通过。

    可写范围只有 personal / workspace（schema 已保证）；basisFiles 只属于 workspace 范围；
    user 记忆需至少一条强认定且完整的本人输入。
    """
    if batch.get("schema_version") != "EvidenceBatch/v2" or plan.get("schema_version") != "ProposalPlan/v2":
        return ["ProposalPlan/v2 必须配合 EvidenceBatch/v2"]
    records = {record["id"]: record for record in batch.get("records", [])}
    errors: list[str] = []
    for index, change in enumerate(plan.get("changes", [])):
        where = f"$.changes[{index}]"
        missing = [ref for ref in change["evidence"] if ref not in records]
        if missing:
            errors.append(f"{where}: 引用了批次中不存在的证据 {missing}")
            continue
        if change["kind"] == "memory" and change["target"] == "user" and not _strong_user_evidence(change["evidence"], records):
            errors.append(f"{where}: user 记忆必须至少引用一条强认定且完整的 direct-user 证据")
        if change["kind"] == "method" and change["method"]["basisFiles"] and change["scope"] != "workspace":
            errors.append(f"{where}: 只有 workspace 范围的方法可以绑定依据文件 basisFiles")
    return errors


def _strong_user_evidence(refs: list[str], records: dict[str, Any]) -> bool:
    return any(records[ref]["kind"] == "direct-user" and records[ref]["attestation"] in STRONG_ATTESTATIONS
               and records[ref]["complete"] for ref in refs)


@dataclass(frozen=True)
class Category:
    id: str
    home: str | None  # 该类公共方法的默认安放 Skill；None 表示不设 Skill（D10：治理类由引擎命令与慢层承担）
    summary: str
    hermes_legacy: str | None = None  # 仅供 migrations.hermes 使用；hermes 退役后可从配置删除


@dataclass(frozen=True)
class ExperienceConfig:
    data_root: str
    public_methods_dir: str
    categories: dict[str, Category]
    skills: dict[str, tuple[str, ...]]  # 已登记的 Skill → 相关类别
    projection_roots: tuple[str, ...] = ()
    skills_root: Path = SKILLS_DIR

    def categories_for_skill(self, skill: str) -> tuple[str, ...]:
        return self.skills.get(skill, ())

    def home_of(self, category: str) -> str | None:
        return self.categories[category].home

    def skill_dir(self, skill: str) -> Path:
        if skill not in self.skills:
            raise ContractError(f"未登记的 Skill：{skill}")
        return self.skills_root / skill

    def public_method_dir(self, skill: str) -> Path:
        """公共方法（进 Git）位置：skills/<skill>/references/<public_methods_dir>/。"""
        return self.skill_dir(skill) / "references" / self.public_methods_dir

    def category_for_hermes(self, legacy: str) -> str | None:
        for category in self.categories.values():
            if category.hermes_legacy == legacy:
                return category.id
        return None


CONFIG_VERSION = 2
_CATEGORY_KEYS = frozenset({"home", "summary", "hermes_legacy"})
_SKILL_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def load_config(path: Path = CONFIG_PATH) -> ExperienceConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ContractError(f"{path}: 顶层必须是映射")
    if raw.get("schema_version") != CONFIG_VERSION:
        raise ContractError(f"{path}: 需要 schema_version: {CONFIG_VERSION}")
    skills_raw = raw.get("skills")
    if not isinstance(skills_raw, dict) or not skills_raw:
        raise ContractError(f"{path}: skills 必须是非空映射（Skill → 相关类别列表）")
    skills: dict[str, tuple[str, ...]] = {}
    for name, cats in skills_raw.items():
        if not isinstance(name, str) or not _SKILL_NAME.match(name):
            raise ContractError(f"{path}: 无效的 Skill 名 {name!r}")
        if not isinstance(cats, list) or not cats or len(set(cats)) != len(cats):
            raise ContractError(f"{path}: skills.{name} 必须是不重复的非空类别列表")
        unknown = [c for c in cats if c not in CATEGORIES]
        if unknown:
            raise ContractError(f"{path}: skills.{name} 含未知类别 {unknown}")
        skills[name] = tuple(cats)
    categories_raw = raw.get("categories")
    if not isinstance(categories_raw, dict) or tuple(categories_raw) != CATEGORIES:
        raise ContractError(f"{path}: categories 必须恰好按序包含 {', '.join(CATEGORIES)}")
    categories: dict[str, Category] = {}
    for cid, item in categories_raw.items():
        if not isinstance(item, dict):
            raise ContractError(f"{path}: categories.{cid} 必须是映射")
        extra = sorted(set(item) - _CATEGORY_KEYS)
        if extra:
            raise ContractError(f"{path}: categories.{cid} 含未知字段 {extra}（配置 v2 只允许 home、summary、hermes_legacy）")
        home = item.get("home", "missing")
        if home == "missing":
            raise ContractError(f"{path}: categories.{cid} 缺少 home（不设 Skill 时写 null）")
        if home is not None:
            if home not in skills:
                raise ContractError(f"{path}: categories.{cid}.home 指向未登记的 Skill {home}")
            if cid not in skills[home]:
                raise ContractError(f"{path}: categories.{cid}.home 为 {home}，但 skills.{home} 未包含 {cid}")
        summary = item.get("summary")
        if not isinstance(summary, str) or not summary.strip():
            raise ContractError(f"{path}: categories.{cid}.summary 必须是非空字符串")
        legacy = item.get("hermes_legacy")
        categories[cid] = Category(cid, home, summary, str(legacy) if legacy else None)
    data_root = raw.get("data_root")
    methods_dir = raw.get("public_methods_dir")
    if not isinstance(data_root, str) or not data_root.strip():
        raise ContractError(f"{path}: data_root 必须是非空字符串")
    if not isinstance(methods_dir, str) or "/" in methods_dir or methods_dir in {"", ".", ".."}:
        raise ContractError(f"{path}: public_methods_dir 必须是单级目录名")
    roots = raw.get("projection_roots") or []
    if not isinstance(roots, list) or not all(isinstance(r, str) and r.strip() for r in roots):
        raise ContractError(f"{path}: projection_roots 必须是非空字符串列表")
    return ExperienceConfig(data_root, methods_dir, categories, skills, tuple(roots))


def config_problems(config: ExperienceConfig) -> list[str]:
    """检查配置与仓库现状的一致性：登记的 Skill 必须存在 Source，skills/ 下的 Skill 必须登记。"""
    problems = [f"{name}: 已登记但缺少 {name}/SKILL.md" for name in config.skills
                if not (config.skills_root / name / "SKILL.md").is_file()]
    if config.skills_root.is_dir():
        for skill in sorted(p for p in config.skills_root.iterdir() if (p / "SKILL.md").is_file()):
            if skill.name not in config.skills:
                problems.append(f"{skill.name}: 存在 Source 但未在 configs/sn-experience.yaml 的 skills 中登记")
    return problems
