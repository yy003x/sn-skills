"""方法 reference：Markdown 正文 + 首行 MethodMetadata/v1 注释。

落点：
- global + active 入口：skills/<entry>/references/methods/<topic>.md（进 Git，附生成的 INDEX.md）
- global + planned 入口：<data>/methods/staging/<category>/<topic>.md
- repo：<data>/methods/repos/<repo_key>/<category>/<topic>.md
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

from sn_experience import contracts, scanner
from sn_experience.contracts import ExperienceConfig
from sn_experience.paths import DataPaths, global_method_dir

PREFIX = "<!-- sn-method "
LEGACY_PREFIX = "<!-- hermes-method "
SUFFIX = " -->\n"
INDEX_NAME = "INDEX.md"
MAX_CONTENT = 40_000
MAX_SOURCES = 32
TOPIC_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
_SENSITIVE_PART = re.compile(r"^(?:\.git|node_modules|\.env(?:\..*)?|(?:auth|credentials|secrets)(?:\..*)?)$", re.I)


class MethodError(ValueError):
    """方法内容、路径或元数据不合法。"""


def sha256(text: str | bytes) -> str:
    data = text.encode("utf-8") if isinstance(text, str) else text
    return hashlib.sha256(data).hexdigest()


def file_hash(path: Path) -> str:
    return sha256(path.read_bytes()) if path.is_file() else "missing"


@dataclass(frozen=True)
class Location:
    scope: str
    category: str
    topic: str
    repo_key: str | None
    path: Path

    @property
    def target(self) -> str:
        if self.scope == "global":
            return f"method:global:{self.category}/{self.topic}.md"
        return f"method:repo:{self.repo_key}/{self.category}/{self.topic}.md"

    @property
    def ref(self) -> str:
        """snapshot 交给模型的更新路径（ProposalPlan.method_change.path）。"""
        return f"{self.category}/{self.topic}.md"


def locate(config: ExperienceConfig, data: DataPaths, scope: str, category: str, topic: str,
           repo_key: str | None = None) -> Location:
    if category not in config.categories:
        raise MethodError(f"未知类别：{category}")
    if not TOPIC_RE.match(topic):
        raise MethodError(f"topic 只能是小写字母、数字和连字符：{topic!r}")
    if scope == "global":
        base = global_method_dir(config, category)
    elif scope == "repo" and repo_key:
        base = data.repo_methods(repo_key, category)
    else:
        raise MethodError("repo 方法需要仓库 key")
    return Location(scope, category, topic, repo_key if scope == "repo" else None, base / f"{topic}.md")


def topic_from_ref(ref: str, category: str) -> str:
    parts = ref.split("/")
    if len(parts) != 2 or parts[0] != category or not parts[1].endswith(".md"):
        raise MethodError(f"方法路径必须是 {category}/<topic>.md：{ref!r}")
    return parts[1][:-3]


# ---------- 正文 ----------

def render_body(method: dict[str, Any]) -> str:
    def bullets(items: list[str]) -> str:
        return "\n".join(f"- {item.strip()}" for item in items)

    def ordered(items: list[str]) -> str:
        return "\n".join(f"{index}. {item.strip()}" for index, item in enumerate(items, 1))

    return (
        f"# {method['title'].strip()}\n\n{method['description'].strip()}\n\n"
        f"## When to Use\n{method['whenToUse'].strip()}\n\n"
        f"## When Not to Use\n{method['whenNotToUse'].strip()}\n\n"
        f"## Preconditions\n{bullets(method['preconditions'])}\n\n"
        f"## Procedure\n{ordered(method['steps'])}\n\n"
        f"## Pitfalls\n{bullets(method['pitfalls'])}\n\n"
        f"## Verification\n{ordered(method['verification'])}\n\n"
        f"## Evidence\n{bullets(method['evidence'])}\n"
    )


def compose(metadata: dict[str, Any], body: str) -> str:
    errors = contracts.definition_errors("method", "metadata", metadata)
    if errors:
        raise MethodError(f"方法元数据无效：{errors[0]}")
    content = f"{PREFIX}{json.dumps(metadata, ensure_ascii=False, separators=(',', ':'))}{SUFFIX}{body}"
    if len(content) > MAX_CONTENT:
        raise MethodError(f"方法超过 {MAX_CONTENT} 字符，未截断也未写入")
    return content


def parse(content: str) -> tuple[dict[str, Any] | None, str]:
    """返回 (metadata, body)。旧 hermes 头部按无元数据处理，正文保持原样。"""
    for prefix in (PREFIX, LEGACY_PREFIX):
        if content.startswith(prefix):
            end = content.find(SUFFIX, len(prefix))
            if end < 0:
                raise MethodError("方法元数据不完整")
            try:
                metadata = json.loads(content[len(prefix):end])
            except json.JSONDecodeError as exc:
                raise MethodError("方法元数据 JSON 损坏") from exc
            body = content[end + len(SUFFIX):]
            return (metadata if prefix == PREFIX else None), body
    return None, content


def section(body: str, name: str) -> str:
    match = re.search(rf"^## {re.escape(name)}\n(.*?)(?=^## |\Z)", body, re.M | re.S)
    return match.group(1).strip() if match else ""


def title_of(body: str, fallback: str) -> str:
    match = re.search(r"^#\s+(.+)$", body, re.M)
    return match.group(1).strip() if match else fallback


def description_of(body: str) -> str:
    after = re.split(r"^#\s+.+$", body, maxsplit=1, flags=re.M)
    text = after[1] if len(after) > 1 else body
    for block in text.strip().split("\n\n"):
        if block.strip() and not block.lstrip().startswith("#"):
            return " ".join(block.split())[:300]
    return ""


# ---------- 构造与核验 ----------

def basis_hash(repo_root: Path, relative: str) -> str:
    parts = relative.split("/")
    if relative.startswith("/") or "\\" in relative or any(p in {"", ".", ".."} or _SENSITIVE_PART.match(p) for p in parts):
        raise MethodError(f"依据文件必须是仓库内非敏感相对路径：{relative}")
    path = repo_root / relative
    if path.resolve() != (repo_root.resolve() / relative) or not path.is_file():
        raise MethodError(f"依据文件不存在或经符号链接改变归属：{relative}")
    if path.stat().st_size > 1_000_000:
        raise MethodError(f"依据文件超过 1 MB：{relative}")
    return sha256(path.read_bytes())


def build(method: dict[str, Any], location: Location, *, repo: dict[str, Any] | None, repo_root: Path | None,
          sources: list[dict[str, str]], recorded_at: str, previous: str | None = None,
          public: bool = False, private_terms: tuple[str, ...] = ()) -> str:
    """public=True 表示结果写入公开 Git（Skill Source），额外按 scanner.scan_public 检查。"""
    errors = contracts.definition_errors("method", "method", method)
    if errors:
        raise MethodError(f"方法字段无效：{errors[0]}")
    strings = [v for value in method.values() for v in (value if isinstance(value, list) else [value])]
    if any(re.search(r"^#{1,6}\s", text, re.M) for text in strings):
        raise MethodError("方法字段不能嵌入 Markdown 标题")
    hit = scanner.scan(json.dumps(method, ensure_ascii=False))
    if hit:
        raise MethodError(f"方法未通过安全扫描：{hit}")
    if location.scope == "global" and method["basisFiles"]:
        raise MethodError("全局方法不能绑定仓库文件 basisFiles")
    basis = []
    for rel in dict.fromkeys(method["basisFiles"]):
        if repo_root is None:
            raise MethodError("绑定依据文件需要仓库源码根")
        basis.append({"path": rel, "hash": basis_hash(repo_root, rel)})
    merged = list(sources)
    if previous:
        old_meta, _ = parse(previous)
        for item in (old_meta or {}).get("sources", []):
            if item not in merged:
                merged.append(item)
    body = render_body(method)
    metadata = {
        "schema_version": "MethodMetadata/v1", "category": location.category, "topic": location.topic,
        "scope": location.scope, "repo": repo if location.scope == "repo" else None, "basis": basis,
        "body_hash": sha256(body), "recorded_at": recorded_at, "sources": merged[:MAX_SOURCES],
    }
    content = compose(metadata, body)
    if public:
        hit = scanner.scan_public(content, private_terms)
        if hit:
            raise MethodError(f"方法将进入公开仓库，未通过发布检查：{hit}")
    return content


def inspect(content: str, *, repo_root: Path | None = None) -> dict[str, Any]:
    """核验单篇方法：元数据、正文 hash、依据文件是否变化；不抛出业务错误，问题写入 issues。"""
    issues: list[str] = []
    try:
        metadata, body = parse(content)
    except MethodError as exc:
        return {"validity": "needs-review", "issues": [str(exc)], "metadata": None, "body": ""}
    if scanner.scan(content):
        return {"validity": "needs-review", "issues": ["未通过安全扫描"], "metadata": metadata, "body": ""}
    if metadata is None:
        issues.append("没有结构化元数据，使用前须核验")
    else:
        meta_errors = contracts.definition_errors("method", "metadata", metadata)
        if meta_errors:
            issues.append(f"元数据无效：{meta_errors[0]}")
        elif sha256(body) != metadata["body_hash"]:
            issues.append("正文在受控写入之外被修改")
        for basis in (metadata or {}).get("basis", []):
            if repo_root is None:
                issues.append(f"无法核验依据文件：{basis['path']}")
                continue
            try:
                if basis_hash(repo_root, basis["path"]) != basis["hash"]:
                    issues.append(f"依据文件已变化：{basis['path']}")
            except MethodError:
                issues.append(f"依据文件缺失或不可核验：{basis['path']}")
    if issues:
        validity = "needs-review"
    elif metadata and metadata["basis"] and repo_root is not None:
        validity = "basis-unchanged"
    else:
        validity = "unverified"
    return {"validity": validity, "issues": issues, "metadata": metadata, "body": body}


# ---------- 枚举与 INDEX ----------

def iter_locations(config: ExperienceConfig, data: DataPaths, repo_key: str | None = None) -> Iterator[Location]:
    for category in config.categories:
        base = global_method_dir(config, category)
        for path in sorted(base.glob("*.md")) if base.is_dir() else []:
            if path.name != INDEX_NAME and not path.is_symlink():
                yield Location("global", category, path.stem, None, path)
        if repo_key:
            repo_dir = data.repo_methods(repo_key, category)
            for path in sorted(repo_dir.glob("*.md")) if repo_dir.is_dir() else []:
                if not path.is_symlink():
                    yield Location("repo", category, path.stem, repo_key, path)


def summary(location: Location, *, repo_root: Path | None = None) -> dict[str, Any]:
    content = location.path.read_text(encoding="utf-8")
    checked = inspect(content, repo_root=repo_root if location.scope == "repo" else None)
    body = checked["body"]
    return {
        "target": location.target, "path": location.ref, "scope": location.scope, "category": location.category,
        "title": title_of(body, location.topic), "description": description_of(body),
        "when_to_use": " ".join(section(body, "When to Use").split())[:300],
        "hash": sha256(content), "validity": checked["validity"], "issues": checked["issues"],
    }


def render_index(category: str, entry: str, rows: list[dict[str, Any]]) -> str:
    lines = [
        f"# {entry} 经验方法索引", "",
        f"<!-- 由 sn-experience 生成（类别 {category}），不要手改；按 When to Use 只读取相关条目。 -->", "",
    ]
    for row in sorted(rows, key=lambda item: item["path"]):
        hint = row["when_to_use"] or row["description"]
        lines.append(f"- [{row['title']}]({row['path'].split('/', 1)[1]})：{hint}")
    if not rows:
        lines.append("（暂无方法）")
    return "\n".join(lines) + "\n"


def index_text(config: ExperienceConfig, data: DataPaths, category: str) -> tuple[Path, str] | None:
    """active 入口返回 (INDEX 路径, 期望内容)；planned 入口不在 Git 中维护 INDEX。"""
    item = config.categories[category]
    if item.entry_status != "active":
        return None
    base = global_method_dir(config, category)
    rows = [summary(loc) for loc in iter_locations(config, data) if loc.scope == "global" and loc.category == category]
    return base / INDEX_NAME, render_index(category, item.entry, rows)
