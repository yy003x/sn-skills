"""SQLite FTS5 检索镜像。Markdown 是事实源，本库可随时由 reindex 重建。

trigram 分词兼容中文；少于 3 个字符的词退回 LIKE。
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any, Iterable

_COLUMNS = ("id", "kind", "scope", "repo_key", "category", "path", "hash", "title", "body")
_DDL = (
    "CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5("
    "id UNINDEXED, kind UNINDEXED, scope UNINDEXED, repo_key UNINDEXED, category UNINDEXED, "
    "path UNINDEXED, hash UNINDEXED, title, body, tokenize='trigram')"
)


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


def search(db: Path, query: str, *, repo_key: str | None = None, kind: str | None = None,
           limit: int = 10) -> list[dict[str, Any]]:
    if not db.is_file():
        return []
    terms = [term for term in query.split() if term]
    if not terms:
        return []
    where = ["(scope = 'global' OR repo_key = ?)"]
    params: list[Any] = [repo_key]
    if kind:
        where.append("kind = ?")
        params.append(kind)
    long_terms = [t for t in terms if len(t) >= 3]
    for term in (t for t in terms if len(t) < 3):
        where.append("(title LIKE ? OR body LIKE ?)")
        params.extend([f"%{term}%"] * 2)
    select = "SELECT id, kind, scope, repo_key, category, path, hash, title, snippet(docs, 8, '[', ']', '…', 24)"
    with closing(_connect(db)) as conn:
        if long_terms:
            match = " AND ".join('"' + t.replace('"', '""') + '"' for t in long_terms)
            sql = f"{select}, bm25(docs, 0, 0, 0, 0, 0, 0, 0, 10.0, 1.0) FROM docs WHERE docs MATCH ? AND {' AND '.join(where)} ORDER BY 10 LIMIT ?"
            rows = conn.execute(sql, [match, *params, limit]).fetchall()
        else:
            sql = f"{select}, 0 FROM docs WHERE {' AND '.join(where)} LIMIT ?"
            rows = conn.execute(sql, [*params, limit]).fetchall()
    keys = ("id", "kind", "scope", "repo_key", "category", "path", "hash", "title", "snippet", "rank")
    return [dict(zip(keys, row)) for row in rows]
