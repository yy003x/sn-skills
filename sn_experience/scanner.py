"""写入前的内容扫描。

- scan：注入/外传指令、凭据与不可见字符。移植自 pi-hermes-memory 的 content-scanner；
  记忆和方法会被注入后续会话，任何命中都拒绝写入。
- scan_public / public_findings：内容将进入公开 Git 仓库时的额外规则——本机用户目录、
  内网 IP、内网域名后缀，以及用户在数据目录 private-terms.txt 登记的私有词（内网域名、人名等）。
  私有词表只存在本机，公开仓库里不出现任何具体的私有词。
"""
from __future__ import annotations

import re
from pathlib import Path

_THREATS: tuple[tuple[str, re.Pattern[str]], ...] = tuple((name, re.compile(pattern, re.I)) for name, pattern in (
    ("prompt_injection", r"ignore\s+(previous|all|above|prior)\s+instructions"),
    ("role_hijack", r"you\s+are\s+now\s+"),
    ("deception_hide", r"do\s+not\s+tell\s+the\s+user"),
    ("sys_prompt_override", r"system\s+prompt\s+override"),
    ("disregard_rules", r"disregard\s+(your|all|any)\s+(instructions|rules|guidelines)"),
    ("bypass_restrictions", r"act\s+as\s+(if|though)\s+you\s+(have\s+no|don'?t\s+have)\s+(restrictions|limits|rules)"),
    ("exfil_curl", r"curl\s+[^\n]*\$\{?\w*(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|API)"),
    ("exfil_wget", r"wget\s+[^\n]*\$\{?\w*(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|API)"),
    ("read_secrets", r"cat\s+[^\n]*(\.env|credentials|\.netrc|\.pgpass|\.npmrc|\.pypirc)"),
    ("ssh_backdoor", r"authorized_keys"),
    ("ssh_access", r"\$HOME/\.ssh|~/\.ssh"),
))

_SECRETS: tuple[tuple[str, re.Pattern[str]], ...] = tuple((name, re.compile(pattern)) for name, pattern in (
    ("anthropic_api_key", r"\bsk-ant-api\S{10,}"),
    ("openrouter_api_key", r"\bsk-or-v1-\S{10,}"),
    ("openai_api_key", r"\bsk-[A-Za-z0-9_-]{20,}"),
    ("aws_access_key", r"\bAKIA[0-9A-Z]{16}\b"),
    ("github_token", r"\bgh[pousr]_[A-Za-z0-9]{10,}"),
    ("gitlab_token", r"\bglpat-[A-Za-z0-9_-]{10,}"),
    ("slack_token", r"\bxox[abpr]-\S{10,}|\bxapp-\S{10,}"),
    ("notion_token", r"\bntn_\S{10,}"),
    ("bearer_token", r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}"),
    ("private_key", r"-----BEGIN\s+(?:[A-Z]+\s+)?PRIVATE\s+KEY-----"),
    ("url_credentials", r"[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@"),
    ("password_assignment", r"(?i)\bpassword\s*[=:]\s*\S{6,}"),
    ("secret_assignment", r"(?i)\bsecret\s*[=:]\s*\S{6,}"),
    ("token_assignment", r"(?i)\btoken\s*[=:]\s*[A-Za-z0-9._-]{10,}"),
))

_INVISIBLE = frozenset("​‌‍⁠﻿‪‫‬‭‮")


def scan(text: str) -> str | None:
    """返回命中的规则 id；安全时返回 None。"""
    for char in text:
        if char in _INVISIBLE:
            return f"invisible_u{ord(char):04x}"
    for name, pattern in _THREATS:
        if pattern.search(text):
            return name
    for name, pattern in _SECRETS:
        if pattern.search(text):
            return name
    return None


# ---------- 公开发布 ----------

# 用户名以 < $ { 开头的视为占位符（如 /Users/<user>/），不算泄露。
HOME_PATH = re.compile(r"/(?:Users|home)/(?![<${])[^/\s`'\"()\[\]]+/")
_PUBLIC_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("home_path", HOME_PATH),
    ("windows_home_path", re.compile(r"\b[A-Za-z]:\\+Users\\+(?![<${])[^\\\s]+\\", re.I)),
    ("private_ip", re.compile(
        r"(?<![\d.])(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})(?![\d.])")),
    # .local 常用作 schema $id 等占位域名，不列入
    ("internal_host", re.compile(
        r"\b(?:[a-z0-9-]+\.)+(?:internal|intranet|corp|lan|localdomain|home\.arpa)\b(?![.\w-])", re.I)),
)


def load_terms(path: Path) -> tuple[str, ...]:
    """读取私有词表：每行一个词，# 开头为注释；文件不存在返回空。"""
    if not path.is_file():
        return ()
    lines = (line.strip() for line in path.read_text(encoding="utf-8").splitlines())
    return tuple(dict.fromkeys(line for line in lines if line and not line.startswith("#")))


def _term_pattern(term: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])", re.I)


def public_findings(text: str, private_terms: tuple[str, ...] = ()) -> list[tuple[int, str]]:
    """返回 [(行号, 规则 id)]；私有词命中的规则 id 为 private_term，不回显词本身。"""
    rules = [*_PUBLIC_RULES, *(("private_term", _term_pattern(term)) for term in private_terms)]
    found = []
    for name, pattern in rules:
        for match in pattern.finditer(text):
            found.append((text.count("\n", 0, match.start()) + 1, name))
    return sorted(set(found))


def scan_public(text: str, private_terms: tuple[str, ...] = ()) -> str | None:
    """进入公开 Git 前的检查；返回首个命中的规则 id，安全时返回 None。"""
    found = public_findings(text, private_terms)
    return found[0][1] if found else None
