"""发布层：snapshot → ProposalPlan → apply，写入带版本 hash 校验、回执与可恢复的索引同步。

只写数据目录中的个人部分（personal / workspace 范围）；公共方法只读，Git 中的任何文件都不由本层写入（D3、PD5）。

流程（apply --allow-write）：
1. 校验 EvidenceBatch/v2 与 ProposalPlan/v2（schema + 语义）及工作区 key，按 host/session/cursor/工作区生成幂等回执 id；
2. 按目标排序加锁，在锁内基于当前内容计算新内容；方法比对 expected_hash，不一致记为 conflict；
3. 先写 applying 回执与待写内容，再逐个原子写入并回读 hash；
4. 同步检索镜像；失败则回执停在 needs-sync，由 recover 续行，不重新调用模型。
"""
from __future__ import annotations

import fcntl
import json
import os
import tempfile
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable, Iterator

from sn_experience import contracts, identity, index, memory, methods
from sn_experience.contracts import ContractError, ExperienceConfig
from sn_experience.paths import DataPaths, make_dir

DATA_FILE_MODE = 0o600
RECEIPT_VERSION = "WriteReceipt/v2"
_PERSONAL_MEMORY = ("user", "memory", "failure")
_WORKSPACE_MEMORY = ("memory", "failure")


def now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def atomic_write(path: Path, content: str, *, mode: int, dir_mode: int = 0o700) -> str:
    """同目录临时文件 + fsync + rename；返回写入后回读的 hash。"""
    make_dir(path.parent, dir_mode)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    dir_fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)
    return methods.file_hash(path)


@dataclass
class Unit:
    target: str
    path: Path
    expected_hash: str
    compute: Callable[[str | None], str]
    status: str = "pending"
    result_hash: str | None = None
    reason: str = ""
    content: str | None = field(default=None, repr=False)

    def receipt(self) -> dict[str, Any]:
        row: dict[str, Any] = {"target": self.target, "status": self.status, "expected_hash": self.expected_hash,
                               "result_hash": self.result_hash}
        if self.reason:
            row["reason"] = self.reason[:1000]
        return row


class Store:
    def __init__(self, config: ExperienceConfig, data: DataPaths) -> None:
        self.config = config
        self.data = replace(data, skills_root=config.skills_root)

    # ---------- 基础 ----------

    @contextmanager
    def locked(self, targets: list[str]) -> Iterator[None]:
        locks = [self.data.checked(self.data.locks / f"{methods.sha256(target)[:24]}.lock")
                 for target in sorted(set(targets))]
        self.data.ensure()
        with ExitStack() as stack:
            for path in locks:
                handle = stack.enter_context(open(path, "a"))
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            yield

    def _write(self, unit: Unit, content: str) -> str:
        """唯一的正文写入口：只写数据目录内、且不在 Skill Source 下的路径。"""
        return atomic_write(self.data.checked(unit.path), content, mode=DATA_FILE_MODE)

    def receipt_path(self, receipt_id: str) -> Path:
        return self.data.checked(self.data.receipts / f"{receipt_id}.json")

    def pending_path(self, receipt_id: str) -> Path:
        return self.data.checked(self.data.state / "pending" / f"{receipt_id}.json")

    def _save_receipt(self, receipt: dict[str, Any]) -> None:
        receipt["updated_at"] = now_iso()
        contracts.validate("write-receipt", receipt)
        atomic_write(self.receipt_path(receipt["id"]), json.dumps(receipt, ensure_ascii=False, indent=2) + "\n",
                     mode=DATA_FILE_MODE)

    def load_receipt(self, receipt_id: str) -> dict[str, Any] | None:
        path = self.receipt_path(receipt_id)
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    # ---------- 目标与检索文档 ----------

    @staticmethod
    def memory_target(scope: str, target: str, workspace_key: str | None) -> str:
        return f"memory:personal:{target}" if scope == "personal" else f"memory:workspace:{workspace_key}:{target}"

    def memory_docs(self, prefix: str, path: Path, scope: str, workspace_key: str | None) -> list[dict[str, Any]]:
        if not path.is_file():
            return []
        entries = memory.parse(path.read_text(encoding="utf-8"))
        return [{"id": f"{prefix}#{i}", "kind": "memory", "scope": scope, "workspace_key": workspace_key,
                 "category": None, "skill": None, "path": prefix, "hash": methods.sha256(entry.text),
                 "title": "", "body": entry.text}
                for i, entry in enumerate(entries)]

    def method_doc(self, location: methods.Location) -> list[dict[str, Any]]:
        if not location.path.is_file():
            return []
        content = location.path.read_text(encoding="utf-8")
        _, body = methods.parse(content)
        return [{"id": location.target, "kind": "method", "scope": location.scope,
                 "workspace_key": location.workspace_key, "category": location.category, "skill": location.skill,
                 "path": location.ref, "hash": methods.sha256(content),
                 "title": methods.title_of(body, location.topic), "body": body}]

    def target_docs(self, target: str) -> list[dict[str, Any]]:
        """由写入目标名重新读取对应文件，生成检索文档（路径总由目标推导，不信任暂存的路径）。"""
        kind, scope, rest = target.split(":", 2)
        if kind == "memory":
            key, name = (None, rest) if scope == "personal" else rest.rsplit(":", 1)
            return self.memory_docs(target, self.data.memory_file(scope, name, key), scope, key)
        if scope == "personal":
            key, (category, name) = None, rest.split("/")
        else:
            key, category, name = rest.split("/")
        return self.method_doc(methods.locate(self.config, self.data, scope, category, name[:-3], key))

    def _workspace(self, batch: dict[str, Any]) -> tuple[dict[str, str], Path | None]:
        """批次中的工作区；key 必须由路径算出（防止写入别的工作区）。返回 (工作区, 存在时的根目录)。"""
        workspace = batch["workspace"]
        identity.validate_workspace(workspace)
        self.data.workspace_dir(workspace["key"])
        root = Path(workspace["path"])
        return workspace, (root if root.is_dir() else None)

    # ---------- snapshot ----------

    def snapshot(self, batch: dict[str, Any]) -> dict[str, Any]:
        """给维护模型的当前状态：记忆条目与方法摘要及其 hash，供 ProposalPlan 引用。公共方法标为只读。"""
        contracts.validate("evidence-batch", batch)
        workspace, root = self._workspace(batch)
        key = workspace["key"]
        mem = []
        for scope, targets in (("personal", _PERSONAL_MEMORY), ("workspace", _WORKSPACE_MEMORY)):
            for target in targets:
                path = self.data.memory_file(scope, target, key)
                entries = memory.parse(path.read_text(encoding="utf-8")) if path.is_file() else []
                mem.append({"target": target, "scope": scope, "hash": methods.file_hash(path),
                            "entries": [{"entry": i, "text": e.text, "last": e.last} for i, e in enumerate(entries)]})
        found = [methods.summary(loc, basis_root=root) for loc in methods.iter_locations(self.config, self.data, key)]
        return {"workspace": workspace,
                "categories": {c.id: c.summary for c in self.config.categories.values()},
                "skills": {name: list(cats) for name, cats in self.config.skills.items()},
                "memory": mem, "methods": found}

    # ---------- apply ----------

    def _units(self, plan: dict[str, Any], batch: dict[str, Any], recorded_at: str, root: Path | None) -> list[Unit]:
        workspace = batch["workspace"]
        key = workspace["key"]
        source = {"host": batch["host"], "session_id": batch["session"]["id"]}
        today = recorded_at[:10]
        units: list[Unit] = []
        for change in plan["changes"]:
            if change["kind"] == "memory":
                scope, target = change["scope"], change["target"]
                path = self.data.memory_file(scope, target, key)
                ops = change["operations"]

                def compute(current: str | None, ops: list[dict[str, Any]] = ops) -> str:
                    entries = memory.parse(current or "")
                    return memory.render(memory.apply_operations(entries, ops, today))

                name = self.memory_target(scope, target, key)
                units.append(Unit(name, path, methods.file_hash(path), compute))
            else:
                category, scope = change["category"], change["scope"]
                topic = change.get("topic") or methods.topic_from_ref(change["path"], category)
                location = methods.locate(self.config, self.data, scope, category, topic, key)
                if "path" in change and not location.path.is_file():
                    raise ContractError(f"要更新的方法不存在：{change['path']}")

                def compute(current: str | None, change: dict[str, Any] = change,
                            location: methods.Location = location) -> str:
                    return methods.build(change["method"], location, workspace=workspace, basis_root=root,
                                         sources=[source], recorded_at=recorded_at, previous=current)

                units.append(Unit(location.target, location.path, change["expected_hash"], compute))
        targets = [unit.target for unit in units]
        if len(set(targets)) != len(targets):
            raise ContractError("同一提案中多个变更指向同一目标，请合并为一个变更")
        return units

    def _prepare(self, unit: Unit) -> None:
        current = unit.path.read_text(encoding="utf-8") if unit.path.is_file() else None
        actual = methods.sha256(current) if current is not None else "missing"
        if unit.target.startswith("method:") and actual != unit.expected_hash:
            unit.status, unit.reason = "conflict", f"版本不符：期望 {unit.expected_hash[:12]}，当前 {actual[:12]}"
            return
        unit.expected_hash = actual
        try:
            content = unit.compute(current)
        except (methods.MethodError, memory.MemoryOpError, ContractError) as exc:
            unit.status, unit.reason = "skipped", str(exc)
            return
        if content == (current or ""):
            unit.status, unit.reason, unit.result_hash = "skipped", "内容无变化", actual
            return
        unit.content, unit.result_hash = content, methods.sha256(content)

    def _sync(self, units: list[Unit]) -> None:
        """检索镜像是派生物，可重复执行。"""
        for unit in units:
            if unit.status not in {"published", "synced"}:
                continue
            index.replace_prefix(self.data.index_db, unit.target, self.target_docs(unit.target))
            unit.status = "synced"

    def apply(self, plan: dict[str, Any], batch: dict[str, Any], *, allow_write: bool,
              model: dict[str, Any] | None = None) -> dict[str, Any]:
        contracts.validate("evidence-batch", batch)
        contracts.validate("proposal-plan", plan)
        problems = contracts.validate_proposal_semantics(plan, batch)
        if problems:
            raise ContractError(f"提案语义校验失败：{problems[0]}")
        if batch["session"].get("child"):
            raise ContractError("子代理或临时会话不进入自动维护")
        if batch.get("settled") is not True:
            raise ContractError("会话未正常结束（settled 不为 true），只登记不学习")
        workspace, root = self._workspace(batch)
        source = {"host": batch["host"], "session_id": batch["session"]["id"], "cursor_to": batch["cursor"]["to"],
                  "workspace_key": workspace["key"]}
        receipt_id = "rcpt_" + methods.sha256(json.dumps(source, sort_keys=True))[:20]
        existing = self.load_receipt(receipt_id)
        if existing and existing["status"] in {"complete", "conflict"}:
            return {**existing, "replayed": True}
        if existing:
            raise ContractError(f"回执 {receipt_id} 处于 {existing['status']}，先运行 recover")
        recorded_at = now_iso()
        units = self._units(plan, batch, recorded_at, root)
        receipt = {"schema_version": RECEIPT_VERSION, "id": receipt_id, "status": "applying",
                   "created_at": recorded_at, "updated_at": recorded_at, "dry_run": not allow_write,
                   "source": source, "model": model, "units": [], "notes": plan["notes"][:1500]}
        if plan["deferred"] or not units:
            receipt["status"] = "complete"
            receipt["units"] = []
            if allow_write:
                self._save_receipt(receipt)
            return receipt
        if not allow_write:
            for unit in units:
                self._prepare(unit)
            receipt["status"] = "conflict" if any(u.status == "conflict" for u in units) else "complete"
            receipt["units"] = [u.receipt() for u in units]
            receipt["preview"] = [{"target": u.target, "path": str(u.path), "chars": len(u.content or "")}
                                  for u in units if u.content is not None]
            return receipt
        pending_file = self.pending_path(receipt_id)
        with self.locked([u.target for u in units]):
            for unit in units:
                self._prepare(unit)
            writes = [u for u in units if u.content is not None]
            pending = {u.target: {"path": str(u.path), "content": u.content} for u in writes}
            atomic_write(pending_file, json.dumps(pending, ensure_ascii=False), mode=DATA_FILE_MODE)
            receipt["units"] = [u.receipt() for u in units]
            self._save_receipt(receipt)
            for unit in writes:
                actual = self._write(unit, unit.content or "")
                if actual != unit.result_hash:
                    unit.status, unit.reason = "conflict", "回读 hash 与写入内容不一致"
                else:
                    unit.status = "published"
            receipt["units"] = [u.receipt() for u in units]
            receipt["status"] = "needs-sync"
            self._save_receipt(receipt)
            try:
                self._sync(units)
            except Exception as exc:  # 派生物同步失败不回滚正文，留给 recover
                receipt["notes"] = f"索引同步失败：{exc}"[:1500]
                receipt["units"] = [u.receipt() for u in units]
                self._save_receipt(receipt)
                return receipt
            receipt["units"] = [u.receipt() for u in units]
            receipt["status"] = "conflict" if any(u.status == "conflict" for u in units) else "complete"
            self._save_receipt(receipt)
            pending_file.unlink(missing_ok=True)
        return receipt

    # ---------- recover ----------

    def recover(self, *, allow_write: bool) -> list[dict[str, Any]]:
        """续行 applying / needs-sync 回执：已写入的只补同步；未写入且版本仍匹配的按暂存内容写入。"""
        results = []
        receipts = self.data.checked(self.data.receipts)
        for path in sorted(receipts.glob("rcpt_*.json")) if receipts.is_dir() else []:
            receipt = json.loads(self.data.checked(path).read_text(encoding="utf-8"))
            if receipt["status"] not in {"applying", "needs-sync"}:
                continue
            if receipt.get("schema_version") != RECEIPT_VERSION:
                # 第一期之前的回执指向旧布局，不能按新布局续行
                results.append({"id": receipt["id"], "status": "legacy", "actions": []})
                continue
            contracts.validate("write-receipt", receipt)
            pending_file = self.pending_path(receipt["id"])
            pending = json.loads(pending_file.read_text(encoding="utf-8")) if pending_file.is_file() else {}
            plan = []
            for row in receipt["units"]:
                item = pending.get(row["target"], {})
                file = self.data.checked(Path(item["path"])) if item else None
                actual = methods.file_hash(file) if file else None
                if row["status"] in {"published", "synced"} or (row["status"] == "pending" and actual == row["result_hash"]):
                    action = "sync"
                elif row["status"] == "pending" and actual == row["expected_hash"] and item:
                    action = "write"
                elif row["status"] == "pending":
                    action = "conflict"
                else:
                    action = "keep"
                plan.append((row, item, action))
            results.append({"id": receipt["id"], "status": receipt["status"],
                            "actions": [{"target": row["target"], "action": action} for row, _, action in plan]})
            if not allow_write:
                continue
            units: list[Unit] = []
            with self.locked([row["target"] for row, _, _ in plan]):
                for row, item, action in plan:
                    unit = Unit(row["target"], Path(item["path"]) if item else Path(), row["expected_hash"],
                                lambda _c: "", status=row["status"], result_hash=row.get("result_hash"),
                                reason=row.get("reason", ""))
                    if action == "write":
                        unit.status = "published" if self._write(unit, item["content"]) == unit.result_hash else "conflict"
                    elif action == "sync":
                        unit.status = "published"
                    elif action == "conflict":
                        unit.status, unit.reason = "conflict", "恢复时目标已被其他写入修改"
                    units.append(unit)
                self._sync(units)
                receipt["units"] = [u.receipt() for u in units]
                receipt["status"] = "conflict" if any(u.status == "conflict" for u in units) else "complete"
                self._save_receipt(receipt)
                pending_file.unlink(missing_ok=True)
            results[-1]["status"] = receipt["status"]
        return results

    # ---------- reindex ----------

    def all_docs(self) -> Iterator[dict[str, Any]]:
        """全部可检索文档：个人记忆与方法、公共方法、各工作区的记忆与方法。"""
        for target in _PERSONAL_MEMORY:
            prefix = self.memory_target("personal", target, None)
            yield from self.memory_docs(prefix, self.data.memory_file("personal", target), "personal", None)
        keys = self.data.workspace_keys()
        for key in keys:
            for target in _WORKSPACE_MEMORY:
                prefix = self.memory_target("workspace", target, key)
                yield from self.memory_docs(prefix, self.data.memory_file("workspace", target, key), "workspace", key)
        for location in methods.iter_locations(self.config, self.data):
            yield from self.method_doc(location)
        for key in keys:
            for location in methods.iter_workspace(self.config, self.data, key):
                yield from self.method_doc(location)

    def reindex(self) -> int:
        """由 Markdown 重建检索镜像；只写数据目录（公共方法的 INDEX.md 由 methods-index 手动生成）。"""
        self.data.ensure()
        return index.rebuild(self.data.index_db, self.all_docs())
