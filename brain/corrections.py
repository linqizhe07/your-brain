"""Corrections log — append-only 记录"agent 说的 vs 你想说的"差异。

这是 v0.3 准备做 preference learning（DPO / Bradley-Terry）的数据源。
v0.2 只是先把数据收起来，不做训练。

格式：JSONL，每行一条 correction。
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional


def append(
    log_path: Path,
    *,
    situation: str,
    agent_output: str,
    correction: str,
    skill: Optional[str] = None,
    notes: str = "",
) -> None:
    """追加一条 correction 到日志。"""
    record = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "situation": situation,
        "agent_output": agent_output,
        "correction": correction,
        "skill": skill,
        "notes": notes,
    }
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_all(log_path: Path) -> list[dict]:
    """读所有 corrections。用于将来 build preference dataset。"""
    if not log_path.exists():
        return []
    out = []
    with log_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


__all__ = ["append", "load_all"]
