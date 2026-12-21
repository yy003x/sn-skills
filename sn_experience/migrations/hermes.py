"""pi-hermes-memory → sn-experience 一次性迁移（已于 2026-12 完成，见 docs/ROADMAP.md）。

保留用于从归档快照重新导入个别条目；引擎运行路径不依赖本模块。

plan 只读，产出每篇方法、每个记忆文件、每份 hermes SKILL.md 正文的去向，供人工审阅后再执行导入：
- 全局方法 → 主入口 references/methods/（planned 入口进暂存区）；含私有主机或本机路径的标记待决定；
- 项目方法 → 按 Git 远端重新计算的仓库 key；临时目录与已不存在的路径只归档；
- governance 与 hermes 自身机制的 reference → sn-experience 设计文档，不作为方法导入；
- 疑似重复的方法聚成合并组，由维护模型逐组生成合并后的方法。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from typing import Any

from sn_experience import identity, memory, methods, scanner
from sn_experience.contracts import ExperienceConfig
from sn_experience.paths import DataPaths

HERMES_HOME = Path("~/.pi/agent/pi-hermes-memory").expanduser()
# hermes 自身学习机制的经验：归 sn-experience 设计输入，不进 wb 方法库。
SELF_TOPICS = frozenset({
    "settled-maintenance-and-model-budgets", "single-model-replacement-budget", "paged-model-mutation-scope",
    "classification", "history-to-skills", "memory-reuse",
})
PUBLIC_HOSTS = frozenset({"github.com", "gitlab.com", "bitbucket.org", "npmjs.com", "www.npmjs.com", "pypi.org"})
_TEMP_ROOTS = ("/tmp/", "/private/tmp/", "/private/var/folders/", "/var/folders/")
_TEMP_NAME = re.compile(r"-test-[A-Za-z0-9]{6}$|installed-session")
_HOME_PATH = scanner.HOME_PATH
_HOST = re.compile(r"\b((?:[a-z0-9-]+\.)+[a-z]{2,})(?=[/:])", re.I)
_LEGACY = "<!-- hermes-method "


def hermes_key(root: str) -> str:
    """复现 hermes projectKey：目录名前缀 + sha256(身份根)[:12]。"""
    name = Path(root).parent.name if Path(root).name == ".git" else Path(root).name
    prefix = re.sub(r"[^\w-]+", "-", name)[:64] or "project"
    return f"{prefix}-{hashlib.sha256(root.encode('utf-8')).hexdigest()[:12]}"


def _legacy_meta(content: str) -> dict[str, Any] | None:
    if not content.startswith(_LEGACY):
        return None
    end = content.find(" -->\n", len(_LEGACY))
    try:
        return json.loads(content[len(_LEGACY):end]) if end > 0 else None
    except json.JSONDecodeError:
        return None


def _candidate_roots(cwd: str) -> list[str]:
    out = []
    path = Path(cwd)
    for base in [path, *list(path.parents)[:4]]:
        for candidate in (base / ".git", base):
            text = os.path.realpath(candidate) if candidate.exists() else str(candidate)
            out.append(text)
    return out


def _key_roots(home: Path, extra: dict[str, str]) -> dict[str, str]:
    """hermes key → 身份根：方法元数据直接提供，其余由 sessions.db 的 cwd 反算。"""
    roots = dict(extra)
    db = home / "database" / "sessions.db"
    if db.is_file():
        with closing(sqlite3.connect(f"file:{db}?mode=ro", uri=True)) as conn:
            for (cwd,) in conn.execute("SELECT DISTINCT cwd FROM sessions WHERE cwd IS NOT NULL"):
                for root in _candidate_roots(cwd):
                    roots.setdefault(hermes_key(root), root)
    return roots


def _resolve(root: str | None, key: str) -> dict[str, Any]:
    if root is None:
        return {"action": "archive", "reason": "无法从元数据或会话记录反查原路径"}
    source = root[:-5] if root.endswith("/.git") else root
    if source.startswith(_TEMP_ROOTS) or source.rstrip("/") in {"/tmp", "/private/tmp"} \
            or _TEMP_NAME.search(key.rsplit("-", 1)[0]):
        return {"action": "archive", "reason": "临时或测试目录", "source": source}
    if not Path(source).is_dir():
        moved = _relocated(Path(source).name)
        if moved:
            return {"action": "decide", "reason": f"原路径已不存在，疑似迁到 {moved['path']}", "source": source,
                    "repo": moved["repo"]}
        return {"action": "archive", "reason": "原路径已不存在", "source": source}
    repo = identity.resolve_repo(source)
    if repo["source"] == "none":
        return {"action": "archive", "reason": "主目录或根目录，没有仓库身份", "source": source}
    if repo["source"] == "path":
        return {"action": "decide", "reason": "非 Git 目录，确认按路径身份导入或归档", "source": source, "repo": repo}
    return {"action": "import", "source": source, "repo": repo}


RELOCATION_PARENTS = ("~/sinan", "~/mycode", "~/skills", "~/lab", "~/lab/*", "~/work", "~",
                      "~/.pi/agent/git/*/*", "~/.pi/personal/git/*/*")


def _relocated(name: str) -> dict[str, Any] | None:
    """在常用父目录中找同名 Git 仓库；恰好一个远端身份时作为搬迁建议。"""
    found: dict[str, dict[str, Any]] = {}
    for pattern in RELOCATION_PARENTS:
        for parent in Path("~").expanduser().glob(pattern[2:]) if pattern != "~" else [Path("~").expanduser()]:
            candidate = parent / name
            if (candidate / ".git").exists():
                repo = identity.resolve_repo(candidate)
                if repo["source"] in {"git-remote", "git-common-dir"}:
                    found.setdefault(repo["key"], {"path": str(candidate), "repo": repo})
    return next(iter(found.values())) if len(found) == 1 else None


def _tokens(text: str) -> set[str]:
    text = text.lower()
    grams = {text[i:i + 2] for i in range(len(text) - 1) if not text[i:i + 2].isspace()}
    return grams | set(re.findall(r"[a-z0-9]{3,}", text))


def _similar(a: dict[str, Any], b: dict[str, Any]) -> float:
    ta, tb = a["_tokens"], b["_tokens"]
    jaccard = len(ta & tb) / max(1, len(ta | tb))
    sa, sb = set(a["topic"].split("-")), set(b["topic"].split("-"))
    return max(jaccard, len(sa & sb) / max(1, min(len(sa), len(sb))) if min(len(sa), len(sb)) >= 3 else 0.0)


def _clusters(rows: list[dict[str, Any]], threshold: float) -> list[list[dict[str, Any]]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row["action"] in {"import", "decide"} and row.get("target"):
            groups[(row["category"], row["target"].rsplit("/", 1)[0])].append(row)
    clusters = []
    for members in groups.values():
        parent = list(range(len(members)))

        def find(i: int) -> int:
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                same_target = members[i]["target"] == members[j]["target"]
                if same_target or _similar(members[i], members[j]) >= threshold:
                    parent[find(i)] = find(j)
        buckets: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for i, row in enumerate(members):
            buckets[find(i)].append(row)
        clusters.extend(b for b in buckets.values() if len(b) > 1)
    return clusters


def plan(config: ExperienceConfig, data: DataPaths, home: Path = HERMES_HOME, threshold: float = 0.45,
         _keep_info: bool = False) -> dict[str, Any]:
    skills_dir = home / "skills"
    refs: list[dict[str, Any]] = []
    meta_roots: dict[str, str] = {}
    files = sorted(skills_dir.glob("hermes-*/references/**/*.md"))
    for file in files:
        meta = _legacy_meta(file.read_text(encoding="utf-8"))
        if meta and meta.get("project"):
            meta_roots[meta["project"]["key"]] = meta["project"]["root"]
    key_roots = _key_roots(home, meta_roots)
    resolved: dict[str, dict[str, Any]] = {}
    private_hosts: set[str] = set()

    def resolve_key(key: str) -> dict[str, Any]:
        if key not in resolved:
            resolved[key] = _resolve(key_roots.get(key), key)
            remote = (resolved[key].get("repo") or {}).get("remote")
            if remote and remote.split("/")[0] not in PUBLIC_HOSTS:
                private_hosts.add(remote.split("/")[0])
        return resolved[key]

    for file in files:
        rel = file.relative_to(skills_dir)
        skill = rel.parts[0]
        category = config.category_for_hermes(skill)
        content = file.read_text(encoding="utf-8")
        meta = _legacy_meta(content)
        _, body = methods.parse(content)
        topic = file.stem
        row: dict[str, Any] = {
            "source": str(rel), "category": category, "topic": topic, "chars": len(content),
            "title": (meta or {}).get("title") or methods.title_of(body, topic),
            "has_metadata": meta is not None, "flags": [],
        }
        row["_tokens"] = _tokens(f"{row['title']} {(meta or {}).get('description', '')}")
        hit = scanner.scan(content)
        if hit:
            row["flags"].append(f"scan:{hit}")
        if not methods.TOPIC_RE.match(topic):
            row["flags"].append("topic-rename")
        if len(rel.parts) > 3 and rel.parts[2] == "projects":
            key = rel.parts[3]
            row["hermes_key"] = key
            info = resolve_key(key)
            row["_info"] = info
            row["action"], row["reason"] = info["action"], info.get("reason", "")
            if info.get("repo"):
                repo_key = info["repo"]["key"]
                row["repo_key"] = repo_key
                row["target"] = f"repo:{repo_key}/{category}/{topic}.md"
            row["scope"] = "repo"
        else:
            row["scope"] = "global"
            if category == "governance" or topic in SELF_TOPICS:
                row["action"], row["reason"] = "design-doc", "学习机制本身的经验，转入 sn-experience 设计文档"
            else:
                row["action"] = "import"
                entry = config.categories[category]
                where = "git" if entry.entry_status == "active" else "staging"
                row["target"] = f"{where}:{entry.entry if where == 'git' else category}/{topic}.md"
        refs.append(row)

    # 全局方法中出现私有主机或本机路径：默认不进 Git，待人工决定降级或脱敏。
    for row in refs:
        if row["scope"] != "global" or row["action"] != "import":
            continue
        content = (skills_dir / row["source"]).read_text(encoding="utf-8")
        hosts = {h.lower() for h in _HOST.findall(content)} & private_hosts
        if hosts:
            row["flags"].append("private-host:" + ",".join(sorted(hosts)))
        if _HOME_PATH.search(content):
            row["flags"].append("home-path")
        if any(f.startswith(("private-host", "home-path", "scan:")) for f in row["flags"]):
            row["action"], row["reason"] = "decide", "含私有主机、本机路径或敏感命中，确认脱敏或降级为项目方法"

    clusters = _clusters(refs, threshold)
    for index_, members in enumerate(clusters, 1):
        for row in members:
            row["cluster"] = index_

    mem_rows = []
    for name, target in (("USER.md", "user"), ("MEMORY.md", "memory"), ("failures.md", "failure")):
        path = home / "memory" / "global" / name
        if path.is_file():
            entries = memory.parse(path.read_text(encoding="utf-8"))
            mem_rows.append({"source": f"memory/global/{name}", "scope": "global", "target": target,
                             "entries": len(entries), "chars": path.stat().st_size, "action": "import"})
    projects = home / "memory" / "projects"
    for directory in sorted(projects.iterdir()) if projects.is_dir() else []:
        if not directory.is_dir():
            continue
        info = resolve_key(directory.name)
        for name, target in (("MEMORY.md", "memory"), ("failures.md", "failure")):
            path = directory / name
            if not path.is_file():
                continue
            row = {"source": f"memory/projects/{directory.name}/{name}", "scope": "repo", "target": target,
                   "entries": len(memory.parse(path.read_text(encoding="utf-8"))), "chars": path.stat().st_size,
                   "action": info["action"], "reason": info.get("reason", ""), "_info": info}
            if info.get("repo"):
                row["repo_key"] = info["repo"]["key"]
            mem_rows.append(row)

    bodies = []
    for skill_md in sorted(skills_dir.glob("hermes-*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8")
        counts = {name: len(re.findall(r"^\s*(?:\d+\.|-)\s", methods.section(text, name), re.M))
                  for name in ("Procedure", "Pitfalls", "Verification")}
        bodies.append({"source": str(skill_md.relative_to(skills_dir)), "category":
                       config.category_for_hermes(skill_md.parent.name), "chars": len(text), "items": counts,
                       "action": "split-review"})

    repo_map = defaultdict(list)
    for key, info in sorted(resolved.items()):
        if info["action"] == "import":
            repo_map[info["repo"]["key"]].append(key)
        else:
            label = f"{info['action']}:{info.get('reason')}" + (f" → {info['repo']['key']}" if info.get("repo") else "")
            repo_map[label].append(key)

    for row in refs:
        row.pop("_tokens", None)
        if not _keep_info:
            row.pop("_info", None)
    if not _keep_info:
        for row in mem_rows:
            row.pop("_info", None)
    counts: dict[str, int] = defaultdict(int)
    for row in refs:
        counts[f"{row['scope']}:{row['action']}"] += 1
    return {
        "schema_version": "HermesImportPlan/v1",
        "hermes_home": str(home),
        "summary": {
            "references": len(refs), "by_action": dict(sorted(counts.items())),
            "clusters": len(clusters), "clustered_references": sum(len(c) for c in clusters),
            "hermes_keys": len(resolved), "new_repo_keys": len([k for k in repo_map if ":" not in k]),
            "memory_files": len(mem_rows), "skill_bodies": len(bodies),
            "private_hosts": sorted(private_hosts),
        },
        "repo_map": {k: v for k, v in sorted(repo_map.items())},
        "references": refs,
        "clusters": [[row["source"] for row in members] for members in clusters],
        "memory": mem_rows,
        "skill_bodies": bodies,
    }


def render_markdown(result: dict[str, Any]) -> str:
    s = result["summary"]
    lines = ["# hermes 迁移清单", "", f"来源：`{result['hermes_home']}`", "", "## 汇总", "",
             "| 项 | 数量 |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in s["by_action"].items()]
    lines += [f"| 合并组 / 涉及方法 | {s['clusters']} / {s['clustered_references']} |",
              f"| hermes 项目 key → 新仓库 key | {s['hermes_keys']} → {s['new_repo_keys']} |",
              f"| 记忆文件 | {s['memory_files']} |", f"| SKILL.md 正文待拆分 | {s['skill_bodies']} |",
              f"| 识别出的私有主机 | {', '.join(s['private_hosts']) or '无'} |", "",
              "## 仓库 key 合并", "", "| 新 key（或归档原因） | 原 hermes key |", "|---|---|"]
    lines += [f"| `{k}` | {', '.join(f'`{x}`' for x in v)} |" for k, v in result["repo_map"].items()]
    lines += ["", "## 全局方法", "", "| 动作 | 来源 | 目标 | 标记 | 合并组 |", "|---|---|---|---|---|"]
    for row in result["references"]:
        if row["scope"] == "global":
            lines.append(f"| {row['action']} | `{row['source']}` | {row.get('target', row.get('reason', ''))} | "
                         f"{' '.join(row['flags'])} | {row.get('cluster', '')} |")
    lines += ["", "## 合并组", ""]
    for index_, members in enumerate(result["clusters"], 1):
        lines.append(f"{index_}. " + "；".join(f"`{m.split('/')[-1]}`" for m in members))
    lines += ["", "## 项目方法", "", "| 动作 | 来源 | 目标或原因 | 合并组 |", "|---|---|---|---|"]
    for row in result["references"]:
        if row["scope"] == "repo":
            lines.append(f"| {row['action']} | `{row['source']}` | {row.get('target', row.get('reason', ''))} | "
                         f"{row.get('cluster', '')} |")
    lines += ["", "## 记忆", "", "| 动作 | 来源 | 目标 | 条目 |", "|---|---|---|---|"]
    for row in result["memory"]:
        target = f"repo:{row.get('repo_key', '')}:{row['target']}" if row["scope"] == "repo" else f"global:{row['target']}"
        shown = target if row["action"] == "import" else f"{row.get('reason', '')}" + (f"（建议 {target}）" if row.get("repo_key") else "")
        lines.append(f"| {row['action']} | `{row['source']}` | {shown} | {row['entries']} |")
    lines += ["", "## SKILL.md 正文", "", "| 来源 | 类别 | Procedure / Pitfalls / Verification |", "|---|---|---|"]
    for row in result["skill_bodies"]:
        i = row["items"]
        lines.append(f"| `{row['source']}` | {row['category']} | {i['Procedure']} / {i['Pitfalls']} / {i['Verification']} |")
    return "\n".join(lines) + "\n"


# ---------- 合并与拆分输入（由维护模型产出，导入前校验） ----------

def check_method_entry(entry: dict[str, Any], private_terms: tuple[str, ...] = ()) -> list[str]:
    """校验一条合并/拆分产出的方法；返回错误列表。private_terms 为本机私有词表。"""
    from sn_experience import contracts

    errors: list[str] = []
    for key in ("sources", "scope", "category", "topic", "method"):
        if key not in entry:
            errors.append(f"缺少字段 {key}")
    if errors:
        return errors
    if entry["scope"] not in {"global", "repo"}:
        errors.append("scope 只能是 global 或 repo")
    if entry["category"] not in contracts.CATEGORIES:
        errors.append(f"未知类别 {entry['category']}")
    if not methods.TOPIC_RE.match(str(entry["topic"])):
        errors.append(f"topic 不合法：{entry['topic']!r}")
    if not isinstance(entry["sources"], list) or not entry["sources"]:
        errors.append("sources 必须是非空列表")
    errors += contracts.definition_errors("method", "method", entry["method"])
    if errors:
        return errors
    method = entry["method"]
    texts = [v for value in method.values() for v in (value if isinstance(value, list) else [value])]
    if any(re.search(r"^#{1,6}\s", text, re.M) for text in texts):
        errors.append("字段中含 Markdown 标题行")
    hit = scanner.scan(json.dumps(method, ensure_ascii=False))
    if hit:
        errors.append(f"安全扫描命中：{hit}")
    if entry["scope"] == "global":
        if method["basisFiles"]:
            errors.append("global 方法 basisFiles 必须为空")
        hit = scanner.scan_public(json.dumps(method, ensure_ascii=False), private_terms)
        if hit:
            errors.append(f"global 方法未通过公开发布检查：{hit}")
    if len(methods.render_body(method)) > methods.MAX_CONTENT - 2000:
        errors.append("方法正文过长")
    return errors


def load_entries(path: Path) -> list[tuple[str, dict[str, Any]]]:
    """读取文件或目录下的 *.json；文件内容可为单个对象、对象列表或 {"methods": [...]}。"""
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    out = []
    for file in files:
        data = json.loads(file.read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else data.get("methods", [data]) if "methods" in data else [data]
        for i, item in enumerate(items):
            out.append((f"{file.name}[{i}]", item))
    return out


# ---------- 导入执行 ----------

DEFAULT_DECISIONS = {
    "accept_relocations": True,     # 原路径不存在但找到同名仓库：按新位置合并
    "non_git": "archive",           # 非 Git 目录的项目方法与记忆：归档
    "global_flagged": "sanitize",   # 含私有主机/本机路径的全局方法：脱敏后导入
    "keep_separate": [],            # 不合并的源文件组（按合并组的源路径列出）
}


def sanitize(text: str, private_hosts: list[str]) -> str:
    """进入公开仓库前的脱敏：本机绝对路径 → ~/，私有主机 → <内网 Git>。"""
    text = _HOME_PATH.sub("~/", text)
    for host in private_hosts:
        text = re.sub(rf"(?:https?://|ssh://(?:[^@/\s]+@)?|[^@\s/]+@)?{re.escape(host)}", "<内网 Git>", text, flags=re.I)
    return text


def _repo_for(row: dict[str, Any], decisions: dict[str, Any]) -> dict[str, Any] | None:
    info = row.get("_info") or {}
    if row["action"] == "import":
        return info.get("repo")
    if row["action"] == "decide" and info.get("repo"):
        reason = info.get("reason", "")
        if reason.startswith("原路径已不存在") and decisions["accept_relocations"]:
            return info["repo"]
        if reason.startswith("非 Git 目录") and decisions["non_git"] == "import":
            return info["repo"]
    return None


def _safe_topic(topic: str) -> str:
    cleaned = re.sub(r"[^a-z0-9-]+", "-", topic.lower()).strip("-")[:80]
    return cleaned or "method"


def apply(config: ExperienceConfig, data: DataPaths, *, home: Path = HERMES_HOME, merges: Path | None = None,
          decisions: dict[str, Any] | None = None, allow_write: bool = False) -> dict[str, Any]:
    from sn_experience.store import DATA_FILE_MODE, GIT_FILE_MODE, Store, atomic_write, now_iso

    decisions = {**DEFAULT_DECISIONS, **(decisions or {})}
    result = plan(config, data, home, _keep_info=True)
    private_hosts = result["summary"]["private_hosts"]
    rows = {row["source"]: row for row in result["references"]}
    store = Store(config, data)
    report: dict[str, Any] = {"methods": [], "memory": [], "skipped": [], "design_input": [], "errors": []}
    writes: list[tuple[Path, str, bool]] = []  # (path, content, in_git)
    taken: set[Path] = set()
    recorded = now_iso()

    def claim(path: Path) -> Path:
        """同一目标被多个来源占用时追加序号，避免静默覆盖。"""
        stem, n = path.stem, 2
        while path in taken:
            path = path.with_name(f"{stem}-{n}.md")
            n += 1
        taken.add(path)
        return path

    def source_of(rel: str) -> list[dict[str, str]]:
        return [{"host": "import", "session_id": f"hermes:{rel}"[:200]}]

    # 1. 合并/拆分产出的方法
    consumed: set[str] = set()
    entries = load_entries(merges) if merges and merges.exists() else []
    for name, entry in entries:
        errors = check_method_entry(entry, store.private_terms)
        if errors:
            report["errors"].append({"entry": name, "errors": errors})
            continue
        sources = [str(src).removeprefix("./") for src in entry["sources"]]
        repo = None
        repo_root = None
        if entry["scope"] == "repo":
            base = [rows[s] for s in sources if s in rows]
            repos = {json.dumps(_repo_for(r, decisions), sort_keys=True) for r in base}
            if len(repos) != 1 or "null" in repos:
                report["errors"].append({"entry": name, "errors": ["源文件不属于同一个可导入仓库"]})
                continue
            repo = json.loads(repos.pop())
            repo_root = identity.source_root(base[0]["_info"]["source"]) if base[0]["_info"].get("source") else None
        try:
            location = methods.locate(config, data, entry["scope"], entry["category"], entry["topic"],
                                      repo["key"] if repo else None)
            location = methods.Location(location.scope, location.category, location.path.stem, location.repo_key,
                                        claim(location.path))
            method = dict(entry["method"])
            if repo_root is None:
                method["basisFiles"] = []
            else:
                method["basisFiles"] = [p for p in method["basisFiles"] if (repo_root / p).is_file()]
            content = methods.build(method, location, repo=repo, repo_root=repo_root,
                                    sources=[s for rel in sources for s in source_of(rel)], recorded_at=recorded)
        except (methods.MethodError, ValueError) as exc:
            report["errors"].append({"entry": name, "errors": [str(exc)]})
            continue
        consumed.update(sources)
        in_git = location.scope == "global" and config.categories[location.category].entry_status == "active"
        writes.append((location.path, content, in_git))
        report["methods"].append({"target": location.target, "from": sources, "kind": "merged"})

    keep_separate = {s for group in decisions["keep_separate"] for s in group}
    # 2. 其余方法原样导入
    for rel, row in rows.items():
        if rel in consumed:
            continue
        if row["action"] == "design-doc":
            report["design_input"].append(rel)
            continue
        is_global = row["scope"] == "global"
        if is_global and row["action"] == "decide" and decisions["global_flagged"] != "sanitize":
            report["skipped"].append({"source": rel, "reason": "全局方法待决定"})
            continue
        repo = None if is_global else _repo_for(row, decisions)
        if not is_global and repo is None:
            report["skipped"].append({"source": rel, "reason": row.get("reason") or "无可导入仓库"})
            continue
        if row.get("cluster") and rel not in keep_separate:
            report["skipped"].append({"source": rel, "reason": f"合并组 {row['cluster']} 缺少合并产出"})
            continue
        content = (home / "skills" / rel).read_text(encoding="utf-8")
        meta = _legacy_meta(content) or {}
        _, body = methods.parse(content)
        if is_global:
            body = sanitize(body, private_hosts)
        hit = scanner.scan(body)
        if hit:
            report["skipped"].append({"source": rel, "reason": f"安全扫描命中 {hit}"})
            continue
        location = methods.locate(config, data, row["scope"], row["category"], _safe_topic(row["topic"]),
                                  repo["key"] if repo else None)
        path = claim(location.path)
        location = methods.Location(location.scope, location.category, path.stem, location.repo_key, path)
        basis = [b for b in meta.get("basis", []) if not is_global and isinstance(b, dict)
                 and set(b) == {"path", "hash"} and re.fullmatch(r"[a-f0-9]{64}", str(b["hash"]))]
        metadata = {
            "schema_version": "MethodMetadata/v1", "category": location.category, "topic": location.topic,
            "scope": location.scope, "repo": repo, "basis": basis, "body_hash": methods.sha256(body),
            "recorded_at": meta.get("recordedAt") if re.fullmatch(r"\d{4}-\d\d-\d\dT[\d:.]+Z", str(meta.get("recordedAt", ""))) else recorded,
            "sources": source_of(rel),
        }
        try:
            new = methods.compose(metadata, body)
        except methods.MethodError as exc:
            report["errors"].append({"entry": rel, "errors": [str(exc)]})
            continue
        in_git = is_global and config.categories[location.category].entry_status == "active"
        writes.append((location.path, new, in_git))
        report["methods"].append({"target": location.target, "from": [rel], "kind": "imported"})

    # 3. 记忆：同一新仓库的多个旧 key 合并，逐条扫描
    merged_mem: dict[tuple[str, str, str | None], list[memory.Entry]] = defaultdict(list)
    for row in result["memory"]:
        repo = None
        if row["scope"] == "repo":
            info = row.get("_info") or {}
            repo = _repo_for({"action": row["action"], "_info": info}, decisions)
            if repo is None:
                report["skipped"].append({"source": row["source"], "reason": row.get("reason") or "无可导入仓库"})
                continue
        entries = memory.parse((home / row["source"]).read_text(encoding="utf-8"))
        bucket = merged_mem[(row["scope"], row["target"], repo["key"] if repo else None)]
        seen = {" ".join(e.text.split()) for e in bucket}
        for entry in entries:
            hit = scanner.scan(entry.text)
            if hit:
                report["skipped"].append({"source": row["source"], "reason": f"条目安全扫描命中 {hit}",
                                          "preview": entry.text[:40]})
                continue
            if " ".join(entry.text.split()) not in seen:
                bucket.append(entry)
                seen.add(" ".join(entry.text.split()))
    for (scope, target, repo_key), entries in sorted(merged_mem.items(), key=lambda kv: str(kv[0])):
        path = data.memory_file(scope, target, repo_key)
        writes.append((path, memory.render(entries), False))
        report["memory"].append({"target": store.memory_target(scope, target, repo_key), "entries": len(entries)})

    # 4. 冲突检查与写入
    existing = [str(path) for path, content, _ in writes if path.exists() and path.read_text(encoding="utf-8") != content]
    report["summary"] = {
        "methods": len(report["methods"]), "merged": sum(1 for m in report["methods"] if m["kind"] == "merged"),
        "memory_files": len(report["memory"]), "memory_entries": sum(m["entries"] for m in report["memory"]),
        "skipped": len(report["skipped"]), "design_input": len(report["design_input"]),
        "errors": len(report["errors"]), "existing_conflicts": len(existing),
        "git_files": sum(1 for _, _, g in writes if g),
    }
    report["existing_conflicts"] = existing
    if not allow_write:
        report["status"] = "preview"
        return report
    if report["errors"] or existing:
        report["status"] = "blocked"
        return report
    data.ensure()
    with store.locked(["import:hermes"]):
        for path, content, in_git in writes:
            if in_git:
                atomic_write(path, content, mode=GIT_FILE_MODE, dir_mode=0o755)
            else:
                if not data.contains(path):
                    raise ValueError(f"拒绝写到数据目录之外：{path}")
                atomic_write(path, content, mode=DATA_FILE_MODE)
        design_dir = data.archive / "design-input"
        for rel in report["design_input"]:
            atomic_write(design_dir / rel.replace("/", "__"), (home / "skills" / rel).read_text(encoding="utf-8"),
                         mode=DATA_FILE_MODE)
        report["documents_indexed"] = store.reindex()
        report["status"] = "complete"
        atomic_write(data.archive / f"hermes-import-{recorded.replace(':', '')}.json",
                     json.dumps(report, ensure_ascii=False, indent=2) + "\n", mode=DATA_FILE_MODE)
    return report
