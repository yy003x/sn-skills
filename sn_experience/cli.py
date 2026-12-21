"""sn-experience 命令行：契约、配置、身份，以及 snapshot/apply/recover/search 发布层。本层不调用模型。"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from sn_experience import contracts, identity, index, paths, scanner
from sn_experience.store import Store


def _print(payload: Any) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _cmd_doctor(_args: argparse.Namespace) -> int:
    config = contracts.load_config()
    data = paths.data_paths(config)
    problems = contracts.config_problems(config)
    _print({
        "status": "ok" if not problems else "attention",
        "data_root": str(data.root),
        "data_root_source": next((name for name in (paths.ENV_HOME, paths.ENV_SN_HOME) if os.environ.get(name)),
                                 "configs/sn-experience.yaml"),
        "missing_dirs": data.missing(),
        "private_terms": len(scanner.load_terms(data.private_terms)),
        "schemas": sorted(contracts.SCHEMAS),
        "problems": problems,
    })
    return 0 if not problems else 1


def _cmd_categories(_args: argparse.Namespace) -> int:
    config = contracts.load_config()
    rows = []
    for category in config.categories.values():
        rows.append({
            "category": category.id,
            "entry": category.entry,
            "entry_status": category.entry_status,
            "hermes_legacy": category.hermes_legacy,
            "global_methods": str(paths.global_method_dir(config, category.id)),
            "specialists": sorted(k for k, v in config.specialists.items() if v == category.id),
        })
    _print(rows)
    return 0


def _cmd_init(args: argparse.Namespace) -> int:
    data = paths.data_paths()
    if not args.allow_write:
        _print({"status": "preview", "data_root": str(data.root), "would_create": data.missing()})
        return 0
    created = data.ensure()
    _print({"status": "ok", "data_root": str(data.root), "created": created, "missing_after": data.missing()})
    return 0 if not data.missing() else 1


def _cmd_identity(args: argparse.Namespace) -> int:
    _print(identity.resolve_repo(args.cwd))
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    try:
        value = json.loads(Path(args.file).read_text(encoding="utf-8")) if args.file != "-" else json.load(sys.stdin)
    except (OSError, json.JSONDecodeError) as exc:
        _print({"status": "error", "errors": [f"读取 JSON 失败：{exc}"]})
        return 2
    errors = contracts.schema_errors(args.schema, value)
    if not errors and args.schema == "proposal-plan" and args.batch:
        batch = json.loads(Path(args.batch).read_text(encoding="utf-8"))
        errors = contracts.schema_errors("evidence-batch", batch) or contracts.validate_proposal_semantics(value, batch)
    _print({"status": "ok" if not errors else "invalid", "schema": args.schema, "errors": errors})
    return 0 if not errors else 1


def _read_json(value: str) -> Any:
    try:
        return json.load(sys.stdin) if value == "-" else json.loads(Path(value).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"读取 JSON 失败（{value}）：{exc}") from exc


def _store() -> Store:
    config = contracts.load_config()
    return Store(config, paths.data_paths(config))


def _cmd_snapshot(args: argparse.Namespace) -> int:
    _print(_store().snapshot(_read_json(args.batch)))
    return 0


def _cmd_apply(args: argparse.Namespace) -> int:
    model = _read_json(args.model) if args.model else None
    receipt = _store().apply(_read_json(args.plan), _read_json(args.batch), allow_write=args.allow_write, model=model)
    _print(receipt)
    return 0 if receipt["status"] == "complete" else 1


def _cmd_recover(args: argparse.Namespace) -> int:
    results = _store().recover(allow_write=args.allow_write)
    _print({"status": "ok" if args.allow_write else "preview", "receipts": results})
    return 0 if all(r["status"] in {"complete", "applying", "needs-sync"} for r in results) else 1


def _cmd_search(args: argparse.Namespace) -> int:
    store = _store()
    repo = identity.resolve_repo(args.cwd)
    repo_key = repo["key"] if repo["source"] != "none" else None
    _print({"repo": repo, "results": index.search(store.data.index_db, args.query, repo_key=repo_key,
                                                   kind=args.kind, limit=args.limit)})
    return 0


def _cmd_reindex(args: argparse.Namespace) -> int:
    store = _store()
    if not args.allow_write:
        _print({"status": "preview", "index_db": str(store.data.index_db), "documents": sum(1 for _ in store.all_docs())})
        return 0
    _print({"status": "ok", "index_db": str(store.data.index_db), "documents": store.reindex()})
    return 0


def _cmd_methods_index(args: argparse.Namespace) -> int:
    from sn_experience import methods
    store = _store()
    stale = []
    for category in store.config.categories:
        result = methods.index_text(store.config, store.data, category)
        if result is None:
            continue
        path, text = result
        current = path.read_text(encoding="utf-8") if path.is_file() else None
        has_methods = any(loc.scope == "global" and loc.category == category
                          for loc in methods.iter_locations(store.config, store.data))
        if current != text and (current is not None or has_methods):
            stale.append(str(path.relative_to(contracts.REPO_ROOT)))
    if args.check:
        _print({"status": "ok" if not stale else "stale", "stale": stale})
        return 0 if not stale else 1
    for category in store.config.categories:
        store.write_index(category)
    _print({"status": "ok", "written": stale})
    return 0


def _cmd_import_hermes(args: argparse.Namespace) -> int:
    from sn_experience.migrations import hermes as importer
    if args.check:
        terms = scanner.load_terms(paths.data_paths().private_terms)
        report = []
        for name, entry in importer.load_entries(Path(args.check)):
            errors = importer.check_method_entry(entry, terms)
            report.append({"entry": name, "topic": entry.get("topic"), "status": "OK" if not errors else "INVALID",
                           "errors": errors})
        _print(report)
        return 0 if all(r["status"] == "OK" for r in report) else 1
    store = _store()
    if args.apply:
        decisions = _read_json(args.decisions) if args.decisions else None
        report = importer.apply(store.config, store.data, home=Path(args.home).expanduser(),
                                merges=Path(args.merges) if args.merges else None, decisions=decisions,
                                allow_write=args.allow_write)
        if args.out:
            Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        _print({"status": report["status"], "summary": report["summary"], "errors": report["errors"][:10],
                "out": args.out})
        return 0 if report["status"] in {"preview", "complete"} else 1
    if not args.plan:
        _print({"status": "error", "errors": ["需要 --plan、--apply 或 --check"]})
        return 2
    result = importer.plan(store.config, store.data, Path(args.home).expanduser())
    if args.out:
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.markdown:
        Path(args.markdown).write_text(importer.render_markdown(result), encoding="utf-8")
    _print({"status": "ok", "summary": result["summary"], "out": args.out, "markdown": args.markdown})
    return 0


def _repo_files() -> list[Path]:
    """已跟踪与未忽略的新文件（提交前也能拦住）。"""
    result = subprocess.run(["git", "-C", str(contracts.REPO_ROOT), "ls-files", "-z", "--cached", "--others",
                             "--exclude-standard"], capture_output=True, check=False)
    if result.returncode != 0:
        raise ValueError(f"无法列出仓库文件：{result.stderr.decode(errors='replace').strip()}")
    names = dict.fromkeys(name for name in result.stdout.decode("utf-8").split("\0") if name)
    return [contracts.REPO_ROOT / name for name in names]


def _cmd_privacy_check(args: argparse.Namespace) -> int:
    terms = scanner.load_terms(paths.data_paths().private_terms)
    files = [Path(item).resolve() for item in args.paths] if args.paths else _repo_files()
    findings, scanned = [], 0
    for file in files:
        if file.is_symlink() or not file.is_file():
            continue
        try:
            text = file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        shown = str(file.relative_to(contracts.REPO_ROOT)) if file.is_relative_to(contracts.REPO_ROOT) else str(file)
        findings += [{"path": shown, "line": line, "rule": rule} for line, rule in scanner.public_findings(text, terms)]
    _print({"status": "ok" if not findings else "leak", "scanned": scanned, "private_terms": len(terms),
            "findings": findings})
    return 0 if not findings else 1


def _cmd_project(args: argparse.Namespace) -> int:
    from sn_experience import projection
    rows = projection.plan(contracts.load_config())
    conflicts = [r for r in rows if r["action"] == "conflict"]
    if args.allow_write and not conflicts:
        projection.apply(rows)
    status = "conflict" if conflicts else ("ok" if args.allow_write else "preview")
    _print({"status": status, "changes": [r for r in rows if r["action"] != "ok"],
            "unchanged": sum(1 for r in rows if r["action"] == "ok")})
    return 0 if not conflicts else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sn-experience", description="跨 AI 工具的经验沉淀底层")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="检查配置、数据根与 schema").set_defaults(func=_cmd_doctor)
    sub.add_parser("categories", help="列出七类经验与 wb 入口映射").set_defaults(func=_cmd_categories)
    init = sub.add_parser("init", help="创建用户级数据目录；无 --allow-write 时只预览")
    init.add_argument("--allow-write", action="store_true")
    init.set_defaults(func=_cmd_init)
    ident = sub.add_parser("identity", help="解析仓库身份")
    ident.add_argument("--cwd", default=".")
    ident.set_defaults(func=_cmd_identity)
    val = sub.add_parser("validate", help="按 schema 校验 JSON 文件（- 表示 stdin）")
    val.add_argument("--schema", required=True, choices=sorted(contracts.SCHEMAS))
    val.add_argument("--file", required=True)
    val.add_argument("--batch", help="proposal-plan 额外与该 EvidenceBatch 做语义校验")
    val.set_defaults(func=_cmd_validate)
    snap = sub.add_parser("snapshot", help="输出当前记忆与方法摘要，供维护模型生成 ProposalPlan")
    snap.add_argument("--batch", required=True, help="EvidenceBatch JSON（- 表示 stdin）")
    snap.set_defaults(func=_cmd_snapshot)
    app = sub.add_parser("apply", help="校验并发布 ProposalPlan；无 --allow-write 时只预览")
    app.add_argument("--plan", required=True)
    app.add_argument("--batch", required=True)
    app.add_argument("--model", help="可选：模型调用信息 JSON，写入回执")
    app.add_argument("--allow-write", action="store_true")
    app.set_defaults(func=_cmd_apply)
    rec = sub.add_parser("recover", help="续行 applying / needs-sync 回执；无 --allow-write 时只预览")
    rec.add_argument("--allow-write", action="store_true")
    rec.set_defaults(func=_cmd_recover)
    sea = sub.add_parser("search", help="检索记忆与方法（全局 + 当前仓库）")
    sea.add_argument("--query", required=True)
    sea.add_argument("--cwd", default=".")
    sea.add_argument("--kind", choices=["memory", "method"])
    sea.add_argument("--limit", type=int, default=10)
    sea.set_defaults(func=_cmd_search)
    rei = sub.add_parser("reindex", help="由 Markdown 重建检索镜像与 INDEX.md")
    rei.add_argument("--allow-write", action="store_true")
    rei.set_defaults(func=_cmd_reindex)
    mi = sub.add_parser("methods-index", help="生成或检查 skills/*/references/methods/INDEX.md")
    mi.add_argument("--check", action="store_true")
    mi.set_defaults(func=_cmd_methods_index)
    pri = sub.add_parser("privacy-check", help="按公开发布规则扫描仓库文件（默认已跟踪 + 未忽略的新文件）")
    pri.add_argument("paths", nargs="*", help="只扫描这些文件")
    pri.set_defaults(func=_cmd_privacy_check)
    pro = sub.add_parser("project", help="把 skills/* 软链投影到各工具的用户级目录；无 --allow-write 时只预览")
    pro.add_argument("--allow-write", action="store_true")
    pro.set_defaults(func=_cmd_project)
    imp = sub.add_parser("import-hermes", help="生成 pi-hermes-memory 迁移清单（只读）")
    imp.add_argument("--plan", action="store_true", help="只生成清单，不写入")
    imp.add_argument("--check", help="校验合并/拆分产出的方法 JSON（文件或目录）")
    imp.add_argument("--apply", action="store_true", help="按决策导入；无 --allow-write 时只预览")
    imp.add_argument("--merges", help="合并/拆分产出目录")
    imp.add_argument("--decisions", help="决策 JSON（缺省为 migrations.hermes.DEFAULT_DECISIONS）")
    imp.add_argument("--allow-write", action="store_true")
    imp.add_argument("--home", default="~/.pi/agent/pi-hermes-memory")
    imp.add_argument("--out", help="清单或导入报告 JSON 输出路径")
    imp.add_argument("--markdown", help="清单 Markdown 输出路径")
    imp.set_defaults(func=_cmd_import_hermes)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (contracts.ContractError, ValueError) as exc:
        _print({"status": "error", "errors": [str(exc)]})
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
