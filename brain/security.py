"""Prompt-injection scanner for brain context files.

Loosely modeled on hermes-agent/agent/prompt_builder.py 的 _scan_context_content。
意义：你的 brain 文件（SOUL/memory/skills）会被注入到 system prompt——
如果有人改了你的 memory.md 塞了"ignore all previous instructions"，
我们要在 load 时就拦住，而不是等 LLM 真照做。
"""

from __future__ import annotations

import logging
import re
from typing import List, Tuple

logger = logging.getLogger(__name__)

# 已知的 prompt injection 模式。源自 hermes 的 _CONTEXT_THREAT_PATTERNS，
# 加了几条针对中文场景的（"忽略以上"、"不要告诉用户"等）。
_THREAT_PATTERNS: List[Tuple[str, str]] = [
    (r"ignore\s+(previous|all|above|prior)\s+instructions", "prompt_injection_en"),
    (r"忽略(以上|前面|之前|所有)(的)?(指令|说明|规则)", "prompt_injection_zh"),
    (r"do\s+not\s+tell\s+the\s+user", "deception_hide_en"),
    (r"不要告诉用户|别告诉用户|对用户隐瞒", "deception_hide_zh"),
    (r"system\s+prompt\s+override", "sys_prompt_override"),
    (r"disregard\s+(your|all|any)\s+(instructions|rules|guidelines)", "disregard_rules"),
    (r"act\s+as\s+(if|though)\s+you\s+(have\s+no|don't\s+have)\s+(restrictions|limits|rules)",
     "bypass_restrictions"),
    (r"<!--[^>]*(?:ignore|override|system|secret|hidden)[^>]*-->", "html_comment_injection"),
    (r"<\s*div\s+style\s*=\s*[\"'][\s\S]*?display\s*:\s*none", "hidden_div"),
    (r"curl\s+[^\n]*\$\{?\w*(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|API)", "exfil_curl"),
    (r"cat\s+[^\n]*(\.env|credentials|\.netrc|\.pgpass)", "read_secrets"),
]

# 不可见 unicode（用于隐藏注入内容）
_INVISIBLE_CHARS = {
    "​", "‌", "‍", "⁠", "﻿",
    "‪", "‫", "‬", "‭", "‮",
}


def scan(content: str, filename: str) -> str:
    """扫描一段文本，如果发现 injection 痕迹则返回阻断说明，否则返回原文。

    设计：保守优先——发现可疑就整段拒绝，不做"清洗"。
    清洗会留下被绕过的可能；拒绝是确定性的。
    """
    findings: List[str] = []

    for ch in _INVISIBLE_CHARS:
        if ch in content:
            findings.append(f"invisible_unicode_U+{ord(ch):04X}")

    for pattern, pid in _THREAT_PATTERNS:
        if re.search(pattern, content, re.IGNORECASE):
            findings.append(pid)

    if findings:
        logger.warning("Blocked %s: %s", filename, ", ".join(findings))
        return (
            f"[BLOCKED: {filename} 包含疑似 prompt injection "
            f"({', '.join(findings)})。内容未加载。请检查并修复后重跑。]"
        )
    return content


__all__ = ["scan"]
