"""写入前的内容安全扫描：注入/外传指令、凭据与不可见字符。

移植自 pi-hermes-memory 的 content-scanner；记忆和方法会被注入后续会话，任何命中都拒绝写入。
"""
from __future__ import annotations

import re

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
