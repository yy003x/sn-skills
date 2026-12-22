"""SQLite FTS5 检索镜像。Markdown 是事实源，本库可随时由 reindex 重建。

trigram 分词兼容中文；少于 3 个字符的词退回 LIKE。检索范围：个人与公共内容，加上当前工作区的内容；
工作区之间互不可见（PD5）。
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any, Iterable

_COLUMNS = ("id", "kind", "scope", "workspace_key", "category", "skill", "path", "hash", "title", "body")
_DDL = (
    "CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5("
    "id UNINDEXED, kind UNINDEXED, scope UNINDEXED, workspace_key UNINDEXED, category UNINDEXED, "
    "skill UNINDEXED, path UNINDEXED, hash UNINDEXED, title, body, tokenize='trigram')"
)
KINDS = ("memory", "method", "session")


def _connect(db: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db, timeout=5)
    conn.execute(_DDL)
    return conn


def replace_prefix(db: Path, prefix: str, docs: Iterable[dict[str, Any]]) -> int:
    """原子替换某个 id 前缀下的全部文档（一个方法文件或一个记忆文件）。"""
    rows = [tuple(doc.get(column) for column in _COLUMNS) for doc in docs]
    with closing(_connect(db)) as conn, conn:
        conn.execute("DELETE FROM docs WHERE id = ? OR id LIKE ?", (prefix, prefix + "#%"))
        conn.executemany(f"INSERT INTO docs ({', '.join(_COLUMNS)}) VALUES ({', '.join('?' * len(_COLUMNS))})", rows)
    return len(rows)


def rebuild(db: Path, docs: Iterable[dict[str, Any]]) -> int:
    tmp = db.with_name(db.name + ".rebuild")
    tmp.unlink(missing_ok=True)
    rows = [tuple(doc.get(column) for column in _COLUMNS) for doc in docs]
    with closing(_connect(tmp)) as conn, conn:
        conn.executemany(f"INSERT INTO docs ({', '.join(_COLUMNS)}) VALUES ({', '.join('?' * len(_COLUMNS))})", rows)
    tmp.replace(db)
    return len(rows)


def search(db: Path, query: str, *, workspace_key: str | None = None, kind: str | None = None,
           categories: tuple[str, ...] | None = None, skill: str | None = None,
           limit: int = 10) -> list[dict[str, Any]]:
    """类别与 Skill 取并集。未指定类别时只看其它条件，空类别集合只保留直接匹配 Skill 的方法。"""
    if not db.is_file():
        return []
    terms = [term for term in query.split() if term]
    if not terms:
        return []
    where = ["(scope IN ('personal', 'public') OR workspace_key = ?)"]
    params: list[Any] = [workspace_key]
    if kind:
        where.append("kind = ?")
        params.append(kind)
    if categories is not None or skill:
        cats = tuple(categories or ())
        clause = [f"category IN ({', '.join('?' * len(cats))})"] if cats else []
        if skill:
            clause.append("skill = ?")
        if not clause:
            return []
        where.append("(" + " OR ".join(clause) + ")")
        params.extend([*cats, *([skill] if skill else [])])
    long_terms = [t for t in terms if len(t) >= 3]
    for term in (t for t in terms if len(t) < 3):
        where.append("(title LIKE ? OR body LIKE ?)")
        params.extend([f"%{term}%"] * 2)
    select = ("SELECT id, kind, scope, workspace_key, category, skill, path, hash, title, "
              "snippet(docs, 9, '[', ']', '…', 24)")
    with closing(_connect(db)) as conn:
        if long_terms:
            match = " AND ".join('"' + t.replace('"', '""') + '"' for t in long_terms)
            sql = f"{select}, bm25(docs, 0, 0, 0, 0, 0, 0, 0, 0, 10.0, 1.0) FROM docs WHERE docs MATCH ? AND {' AND '.join(where)} ORDER BY 11 LIMIT ?"
            rows = conn.execute(sql, [match, *params, limit]).fetchall()
        else:
            sql = f"{select}, 0 FROM docs WHERE {' AND '.join(where)} LIMIT ?"
            rows = conn.execute(sql, [*params, limit]).fetchall()
    keys = ("id", "kind", "scope", "workspace_key", "category", "skill", "path", "hash", "title", "snippet", "rank")
    return [dict(zip(keys, row)) for row in rows]
