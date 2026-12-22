"""方法 reference：Markdown 正文 + 首行 MethodMetadata 注释（新写入 v2；Git 中的旧方法仍是 v1，只读）。

三种范围：
- public：已登记 Skill 的 skills/<skill>/references/methods/<topic>.md（进 Git，附按 Skill 生成的 INDEX.md）；
  只读，只经本人审阅（promote / place-methods）更新，locate 不返回它
- personal：<data>/methods/personal/<category>/<topic>.md
- workspace：<data>/workspaces/<key>/methods/<category>/<topic>.md（basisFiles 相对工作区根）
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
from sn_experience.paths import DataPaths

PREFIX = "<!-- sn-method "
LEGACY_PREFIX = "<!-- hermes-method "
SUFFIX = " -->\n"
INDEX_NAME = "INDEX.md"
MAX_CONTENT = 40_000
MAX_SOURCES = 32
WRITABLE_SCOPES = ("personal", "workspace")
_METADATA_SCHEMAS = {"MethodMetadata/v1": "method.v1", "MethodMetadata/v2": "method"}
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
    workspace_key: str | None
    path: Path
    skill: str | None = None  # 只有 public 方法有：所在 Skill

    @property
    def target(self) -> str:
        if self.scope == "public":
            return f"method:public:{self.skill}/{self.topic}.md"
        if self.scope == "personal":
            return f"method:personal:{self.category}/{self.topic}.md"
        return f"method:workspace:{self.workspace_key}/{self.category}/{self.topic}.md"

    @property
    def ref(self) -> str:
        """snapshot 交给模型的路径；personal / workspace 可作 ProposalPlan.method_change.path 更新。"""
        return f"{self.skill}/{self.topic}.md" if self.scope == "public" else f"{self.category}/{self.topic}.md"


def locate(config: ExperienceConfig, data: DataPaths, scope: str, category: str, topic: str,
           workspace_key: str | None = None) -> Location:
    """可写方法的位置；只在数据目录内。公共方法只读，不经此函数定位。"""
    if category not in config.categories:
        raise MethodError(f"未知类别：{category}")
    if not TOPIC_RE.match(topic):
        raise MethodError(f"topic 只能是小写字母、数字和连字符：{topic!r}")
    try:
        if scope == "personal":
            base = data.personal_methods(category)
        elif scope == "workspace" and workspace_key:
            base = data.workspace_methods(workspace_key, category)
        elif scope == "workspace":
            raise MethodError("工作区方法需要工作区 key")
        else:
            raise MethodError(f"方法范围 {scope!r} 不可写；公共方法只经本人审阅更新")
    except ValueError as exc:
        raise MethodError(str(exc)) from exc
    path = data.checked(base / f"{topic}.md")
    return Location(scope, category, topic, workspace_key if scope == "workspace" else None, path)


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


def metadata_errors(metadata: dict[str, Any]) -> list[str]:
    """按元数据自身的版本校验：v2 为当前格式，v1 只出现在 Git 旧方法与迁移前数据中。"""
    kind = _METADATA_SCHEMAS.get(str(metadata.get("schema_version")))
    if kind is None:
        return [f"未知的元数据版本：{metadata.get('schema_version')!r}"]
    return contracts.definition_errors(kind, "metadata", metadata)


def compose(metadata: dict[str, Any], body: str) -> str:
    errors = metadata_errors(metadata)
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

def basis_hash(root: Path, relative: str) -> str:
    parts = relative.split("/")
    if relative.startswith("/") or "\\" in relative or any(p in {"", ".", ".."} or _SENSITIVE_PART.match(p) for p in parts):
        raise MethodError(f"依据文件必须是工作区内非敏感相对路径：{relative}")
    path = root / relative
    if path.resolve() != (root.resolve() / relative) or not path.is_file():
        raise MethodError(f"依据文件不存在或经符号链接改变归属：{relative}")
    if path.stat().st_size > 1_000_000:
        raise MethodError(f"依据文件超过 1 MB：{relative}")
    return sha256(path.read_bytes())


def build(method: dict[str, Any], location: Location, *, workspace: dict[str, str] | None, basis_root: Path | None,
          sources: list[dict[str, str]], recorded_at: str, previous: str | None = None) -> str:
    """生成个人或工作区方法（MethodMetadata/v2）；basis_root 为工作区根，只有 workspace 范围可以绑定依据文件。"""
    if location.scope not in WRITABLE_SCOPES:
        raise MethodError(f"方法范围 {location.scope!r} 不可写")
    errors = contracts.definition_errors("method", "method", method)
    if errors:
        raise MethodError(f"方法字段无效：{errors[0]}")
    strings = [v for value in method.values() for v in (value if isinstance(value, list) else [value])]
    if any(re.search(r"^#{1,6}\s", text, re.M) for text in strings):
        raise MethodError("方法字段不能嵌入 Markdown 标题")
    hit = scanner.scan(json.dumps(method, ensure_ascii=False))
    if hit:
        raise MethodError(f"方法未通过安全扫描：{hit}")
    if location.scope != "workspace" and method["basisFiles"]:
        raise MethodError("只有工作区方法可以绑定依据文件 basisFiles")
    basis = []
    for rel in dict.fromkeys(method["basisFiles"]):
        if basis_root is None:
            raise MethodError("绑定依据文件需要工作区目录存在")
        basis.append({"path": rel, "hash": basis_hash(basis_root, rel)})
    merged = list(sources)
    if previous:
        old_meta, _ = parse(previous)
        for item in (old_meta or {}).get("sources", []):
            if item not in merged:
                merged.append(item)
    body = render_body(method)
    ws = {"key": workspace["key"], "name": workspace["name"]} if location.scope == "workspace" and workspace else None
    if location.scope == "workspace" and (ws is None or ws["key"] != location.workspace_key):
        raise MethodError("工作区方法的工作区与目标位置不一致")
    metadata = {
        "schema_version": "MethodMetadata/v2", "category": location.category, "topic": location.topic,
        "scope": location.scope, "workspace": ws, "basis": basis,
        "body_hash": sha256(body), "recorded_at": recorded_at, "sources": merged[:MAX_SOURCES],
    }
    return compose(metadata, body)


def inspect(content: str, *, basis_root: Path | None = None) -> dict[str, Any]:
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
        meta_errors = metadata_errors(metadata)
        if meta_errors:
            issues.append(f"元数据无效：{meta_errors[0]}")
        elif sha256(body) != metadata["body_hash"]:
            issues.append("正文在受控写入之外被修改")
        for basis in (metadata or {}).get("basis", []):
            if basis_root is None:
                issues.append(f"无法核验依据文件：{basis['path']}")
                continue
            try:
                if basis_hash(basis_root, basis["path"]) != basis["hash"]:
                    issues.append(f"依据文件已变化：{basis['path']}")
            except MethodError:
                issues.append(f"依据文件缺失或不可核验：{basis['path']}")
    if issues:
        validity = "needs-review"
    elif metadata and metadata["basis"] and basis_root is not None:
        validity = "basis-unchanged"
    else:
        validity = "unverified"
    return {"validity": validity, "issues": issues, "metadata": metadata, "body": body}


# ---------- 枚举与 INDEX ----------

def _public_category(path: Path, skill_categories: tuple[str, ...]) -> str:
    """公共方法的类别取自元数据；缺失或无效时取所在 Skill 的第一个相关类别。"""
    try:
        metadata, _ = parse(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, MethodError):
        metadata = None
    category = (metadata or {}).get("category")
    return category if category in contracts.CATEGORIES else skill_categories[0]


def iter_public(config: ExperienceConfig, skill: str | None = None) -> Iterator[tuple[str, Location]]:
    """枚举已登记 Skill 的公共方法，返回 (skill, Location)。"""
    for name, skill_categories in config.skills.items():
        if skill is not None and name != skill:
            continue
        base = config.public_method_dir(name)
        for path in sorted(base.glob("*.md")) if base.is_dir() else []:
            if path.name != INDEX_NAME and not path.is_symlink():
                yield name, Location("public", _public_category(path, skill_categories), path.stem, None, path,
                                     skill=name)


def _iter_dir(base: Path) -> Iterator[Path]:
    for path in sorted(base.glob("*.md")) if base.is_dir() else []:
        if not path.is_symlink() and TOPIC_RE.match(path.stem):
            yield path


def iter_workspace(config: ExperienceConfig, data: DataPaths, workspace_key: str) -> Iterator[Location]:
    """仅枚举一个工作区的方法，重建索引时无需重复扫描公共和个人目录。"""
    for category in config.categories:
        for path in _iter_dir(data.workspace_methods(workspace_key, category)):
            yield Location("workspace", category, path.stem, workspace_key, path)


def iter_locations(config: ExperienceConfig, data: DataPaths, workspace_key: str | None = None) -> Iterator[Location]:
    """当前会话可见的方法：公共、个人，以及给定工作区的方法（工作区之间互不可见）。"""
    for _skill, location in iter_public(config):
        yield location
    for category in config.categories:
        for path in _iter_dir(data.personal_methods(category)):
            yield Location("personal", category, path.stem, None, path)
    if workspace_key:
        yield from iter_workspace(config, data, workspace_key)


def summary(location: Location, *, basis_root: Path | None = None) -> dict[str, Any]:
    content = location.path.read_text(encoding="utf-8")
    checked = inspect(content, basis_root=basis_root if location.scope == "workspace" else None)
    body = checked["body"]
    return {
        "target": location.target, "path": location.ref, "scope": location.scope, "category": location.category,
        "skill": location.skill, "writable": location.scope in WRITABLE_SCOPES,
        "title": title_of(body, location.topic), "description": description_of(body),
        "when_to_use": " ".join(section(body, "When to Use").split())[:300],
        "hash": sha256(content), "validity": checked["validity"], "issues": checked["issues"],
    }


def render_index(skill: str, categories: tuple[str, ...], rows: list[dict[str, Any]]) -> str:
    lines = [
        f"# {skill} 经验方法索引", "",
        f"<!-- 由 sn-experience 生成（类别 {', '.join(categories)}），不要手改；按 When to Use 只读取相关条目。 -->", "",
    ]
    for row in sorted(rows, key=lambda item: item["path"]):
        hint = row["when_to_use"] or row["description"]
        lines.append(f"- [{row['title']}]({row['path'].split('/', 1)[1]})：{hint}")
    if not rows:
        lines.append("（暂无方法）")
    return "\n".join(lines) + "\n"


def index_text(config: ExperienceConfig, skill: str) -> tuple[Path, str, int]:
    """返回 (INDEX 路径, 期望内容, 公共方法篇数)；按 Skill 汇总其目录下全部公共方法。"""
    rows = [summary(loc) for _name, loc in iter_public(config, skill)]
    base = config.public_method_dir(skill)
    return base / INDEX_NAME, render_index(skill, config.categories_for_skill(skill), rows), len(rows)
