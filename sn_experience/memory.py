"""记忆文件：条目以独立一行的 `§` 分隔，条目末尾带 created/last 注释（沿用 hermes 格式，便于导入）。"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import Any

from sn_experience import scanner

DELIMITER = "\n§\n"
MAX_ENTRY = 4_000
MAX_FILE = 200_000
_META = re.compile(r"\s*<!--\s*created=([^,\s]+),\s*last=([^,\s]+)(?:,\s*category=([a-z-]+))?\s*-->\s*$")


class MemoryOpError(ValueError):
    """记忆操作无法唯一定位或违反约束。"""


@dataclass(frozen=True)
class Entry:
    text: str
    created: str
    last: str
    category: str | None = None

    def render(self) -> str:
        tail = f", category={self.category}" if self.category else ""
        return f"{self.text} <!-- created={self.created}, last={self.last}{tail} -->"


def parse(content: str) -> list[Entry]:
    entries: list[Entry] = []
    for chunk in content.split(DELIMITER):
        chunk = chunk.strip()
        if not chunk:
            continue
        match = _META.search(chunk)
        if match:
            entries.append(Entry(chunk[:match.start()].rstrip(), match.group(1), match.group(2), match.group(3)))
        else:
            entries.append(Entry(chunk, "unknown", "unknown"))
    return entries


def render(entries: list[Entry]) -> str:
    return (DELIMITER.join(entry.render() for entry in entries) + "\n") if entries else ""


def _normalize(text: str) -> str:
    return " ".join(text.split())


def _find(entries: list[Entry], op: dict[str, Any]) -> int:
    if "entry" in op:
        index = op["entry"]
        if not 0 <= index < len(entries):
            raise MemoryOpError(f"条目序号越界：{index}")
        if "old_text" in op and op["old_text"] not in entries[index].text:
            raise MemoryOpError(f"条目 {index} 不包含 old_text，可能已被并发修改")
        return index
    hits = [i for i, entry in enumerate(entries) if op["old_text"] in entry.text]
    if len(hits) != 1:
        raise MemoryOpError(f"old_text 匹配到 {len(hits)} 个条目，必须恰好 1 个")
    return hits[0]


def _checked(text: str) -> str:
    text = text.strip()
    if not text or len(text) > MAX_ENTRY:
        raise MemoryOpError(f"条目必须非空且不超过 {MAX_ENTRY} 字符")
    if "§" in text.splitlines():
        raise MemoryOpError("条目不能包含分隔行 §")
    hit = scanner.scan(text)
    if hit:
        raise MemoryOpError(f"条目未通过安全扫描：{hit}")
    return text


def apply_operations(entries: list[Entry], operations: list[dict[str, Any]], today: str) -> list[Entry]:
    """按顺序应用 add/replace/remove/dedupe；任一操作无法唯一定位即整体失败。"""
    result = list(entries)
    for op in operations:
        action = op["action"]
        if action == "add":
            text = _checked(op["content"])
            same = [i for i, entry in enumerate(result) if _normalize(entry.text) == _normalize(text)]
            if same:
                result[same[0]] = replace(result[same[0]], last=today)
            else:
                result.append(Entry(text, today, today, op.get("category")))
        elif action == "replace":
            index = _find(result, op)
            result[index] = replace(result[index], text=_checked(op["content"]), last=today,
                                    category=op.get("category", result[index].category))
        elif action in {"remove", "dedupe"}:
            del result[_find(result, op)]
        else:
            raise MemoryOpError(f"未知操作：{action}")
    if len(render(result)) > MAX_FILE:
        raise MemoryOpError(f"记忆文件将超过 {MAX_FILE} 字符，需先合并或删除条目")
    return result
