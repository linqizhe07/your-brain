"""Frozen snapshot of brain state.

抄自 hermes-agent/tools/memory_tool.py 的 frozen snapshot 思想。

设计：
- 一次 CLI 调用启动时，capture 一份 brain 数据快照
- 同一调用内所有 prompt 组装都用这个快照——保证一致性
- 不在调用中途重读文件
- snapshot 是 immutable 的（dataclass(frozen=True)）

这一层的存在意义：
- 即使 v0.3 是无状态 CLI，一次 `ingest` 调用中 LLM 可能多次"思考"
  这些思考必须基于同一份 brain 数据，否则结果不一致
- 把 brain 数据导出到 Hermes / Claude 时，snapshot 保证"导出的就是看到的"
- 给将来 v0.4 daemon mode 留接口：daemon 启动时 capture，定期 refresh
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import yaml

from brain.security import scan
from brain.store import MemoryStore, parse_entries


@dataclass(frozen=True)
class Snapshot:
    """Immutable brain state at a point in time.

    所有字段都已 injection-scanned。
    """
    soul: str                       # SOUL.md content
    user_entries: tuple             # USER.md 条目（tuple，不可变）
    memory_entries: tuple           # MEMORY.md 条目
    preferences: Dict[str, Any]     # preferences.yaml 解析后
    root: Path
    captured_at: datetime

    # 便捷访问

    @property
    def name(self) -> str:
        return (self.preferences.get("identity") or {}).get("name") or "用户"

    @property
    def one_liner(self) -> str:
        return (self.preferences.get("identity") or {}).get("one_liner") or ""

    @property
    def hard_rules(self) -> list:
        return self.preferences.get("hard_rules") or []

    @property
    def defaults(self) -> Dict[str, Any]:
        return self.preferences.get("defaults") or {}

    @property
    def red_lines(self) -> list:
        return self.preferences.get("red_lines") or []

    @property
    def permissions(self) -> Dict[str, list]:
        return self.preferences.get("permissions") or {}

    @property
    def user_text(self) -> str:
        """USER.md 条目拼成 markdown 段（给 prompt 用）。"""
        return "\n".join(f"- {e}" for e in self.user_entries)

    @property
    def memory_text(self) -> str:
        """MEMORY.md 条目拼成 markdown 段。"""
        return "\n".join(f"- {e}" for e in self.memory_entries)


def _read_text_scanned(path: Path) -> str:
    if not path.exists():
        return ""
    raw = path.read_text(encoding="utf-8")
    return scan(raw, path.name)


def _read_soul(root: Path) -> str:
    """SOUL.md 优先，否则回退到 v0.1 的 persona.md。"""
    soul = root / "SOUL.md"
    if soul.exists():
        return _read_text_scanned(soul)
    legacy = root / "persona.md"
    if legacy.exists():
        return _read_text_scanned(legacy)
    return ""


def _read_preferences(root: Path) -> Dict[str, Any]:
    prefs_path = root / "preferences.yaml"
    if not prefs_path.exists():
        return {}
    raw = prefs_path.read_text(encoding="utf-8")
    scanned = scan(raw, prefs_path.name)
    if scanned.startswith("[BLOCKED"):
        return {"_load_error": "preferences.yaml 触发 injection 拦截"}
    try:
        return yaml.safe_load(scanned) or {}
    except yaml.YAMLError as e:
        return {"_load_error": f"preferences.yaml 解析失败: {e}"}


def capture(root: Path) -> Snapshot:
    """读 root 下所有 brain 文件，返回 immutable snapshot。"""
    root = Path(root)
    store = MemoryStore(root)

    # 跳过 store 的 entry parsing，因为 v0.2 的 memory.md 可能不是 entry 格式
    # store 内部已经做过 injection scan
    soul = _read_soul(root)
    user_entries = tuple(store.read_entries("user"))
    memory_entries = tuple(store.read_entries("memory"))
    prefs = _read_preferences(root)

    return Snapshot(
        soul=soul,
        user_entries=user_entries,
        memory_entries=memory_entries,
        preferences=prefs,
        root=root,
        captured_at=datetime.now(),
    )


__all__ = ["Snapshot", "capture"]
