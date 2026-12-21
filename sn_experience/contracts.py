"""sn-experience 契约：schema 校验与经验分类配置。

schema 是宿主适配器（Pi 扩展、Claude/Codex hook、OpenCode 插件）与底层之间唯一的数据协议；
业务语义校验（如 user 记忆只接受强认定输入）在 schema 之外由 validate_proposal_semantics 完成。
"""
from __future__ import annotations

import json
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
SCHEMAS = {
    "evidence-batch": "evidence-batch.v1.schema.json",
    "method": "method.v1.schema.json",
    "proposal-plan": "proposal-plan.v1.schema.json",
    "write-receipt": "write-receipt.v1.schema.json",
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
    """校验提案与证据批次之间的引用和授权关系；返回错误列表，空表示通过。"""
    records = {record["id"]: record for record in batch.get("records", [])}
    errors: list[str] = []
    for index, change in enumerate(plan.get("changes", [])):
        where = f"$.changes[{index}]"
        missing = [ref for ref in change["evidence"] if ref not in records]
        if missing:
            errors.append(f"{where}: 引用了批次中不存在的证据 {missing}")
            continue
        if change["kind"] == "memory" and change["target"] == "user":
            strong = [
                ref for ref in change["evidence"]
                if records[ref]["kind"] == "direct-user"
                and records[ref]["attestation"] in STRONG_ATTESTATIONS
                and records[ref]["complete"]
            ]
            if not strong:
                errors.append(f"{where}: user 记忆必须至少引用一条强认定且完整的 direct-user 证据")
        if change["kind"] == "method":
            basis = change["method"]["basisFiles"]
            if change["scope"] == "global" and basis:
                errors.append(f"{where}: 全局方法不能绑定仓库文件 basisFiles")
        if change["kind"] in {"memory", "method"} and change["scope"] == "repo" and batch["repo"]["source"] == "none":
            errors.append(f"{where}: 当前会话没有仓库身份，不能写入 repo 范围")
    return errors


@dataclass(frozen=True)
class Category:
    id: str
    entry: str
    source: Path
    entry_status: str
    summary: str
    hermes_legacy: str | None = None  # 仅供 migrations.hermes 使用；hermes 退役后可从配置删除


@dataclass(frozen=True)
class ExperienceConfig:
    data_root: str
    global_methods_dir: str
    categories: dict[str, Category]
    specialists: dict[str, str]
    projection_roots: tuple[str, ...] = ()

    def category_for_entry(self, entry: str) -> str | None:
        for category in self.categories.values():
            if category.entry == entry:
                return category.id
        return self.specialists.get(entry)

    def category_for_hermes(self, legacy: str) -> str | None:
        for category in self.categories.values():
            if category.hermes_legacy == legacy:
                return category.id
        return None


def load_config(path: Path = CONFIG_PATH) -> ExperienceConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ContractError(f"{path}: 顶层必须是映射")
    categories_raw = raw.get("categories")
    if not isinstance(categories_raw, dict) or tuple(categories_raw) != CATEGORIES:
        raise ContractError(f"{path}: categories 必须恰好按序包含 {', '.join(CATEGORIES)}")
    categories: dict[str, Category] = {}
    entries: set[str] = set()
    for cid, item in categories_raw.items():
        try:
            category = Category(
                id=cid,
                entry=str(item["entry"]),
                source=REPO_ROOT / str(item["source"]),
                entry_status=str(item["entry_status"]),
                summary=str(item["summary"]),
                hermes_legacy=str(item["hermes_legacy"]) if item.get("hermes_legacy") else None,
            )
        except (KeyError, TypeError, AttributeError) as exc:
            raise ContractError(f"{path}: categories.{cid} 缺少字段 {exc}") from exc
        if category.entry_status not in {"active", "planned"}:
            raise ContractError(f"{path}: categories.{cid}.entry_status 只能是 active 或 planned")
        if category.entry in entries:
            raise ContractError(f"{path}: 入口 {category.entry} 被多个类别使用")
        entries.add(category.entry)
        categories[cid] = category
    specialists = raw.get("specialists") or {}
    if not isinstance(specialists, dict):
        raise ContractError(f"{path}: specialists 必须是映射")
    for entry, cid in specialists.items():
        if cid not in categories:
            raise ContractError(f"{path}: specialists.{entry} 指向未知类别 {cid}")
        if entry in entries:
            raise ContractError(f"{path}: {entry} 不能同时是主入口和专项 Skill")
    data_root = raw.get("data_root")
    methods_dir = raw.get("global_methods_dir")
    if not isinstance(data_root, str) or not data_root.strip():
        raise ContractError(f"{path}: data_root 必须是非空字符串")
    if not isinstance(methods_dir, str) or "/" in methods_dir or methods_dir in {"", ".", ".."}:
        raise ContractError(f"{path}: global_methods_dir 必须是单级目录名")
    roots = raw.get("projection_roots") or []
    if not isinstance(roots, list) or not all(isinstance(r, str) and r.strip() for r in roots):
        raise ContractError(f"{path}: projection_roots 必须是非空字符串列表")
    return ExperienceConfig(data_root, methods_dir, categories, {str(k): str(v) for k, v in specialists.items()},
                            tuple(roots))


def config_problems(config: ExperienceConfig) -> list[str]:
    """检查配置与仓库现状的一致性（active 入口必须存在 Source）。"""
    problems: list[str] = []
    for category in config.categories.values():
        exists = (category.source / "SKILL.md").is_file()
        if category.entry_status == "active" and not exists:
            problems.append(f"{category.id}: active 入口缺少 {category.source.relative_to(REPO_ROOT)}/SKILL.md")
        if category.entry_status == "planned" and exists:
            problems.append(f"{category.id}: {category.entry} 已存在 Source，应改为 active")
    return problems
