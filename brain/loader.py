"""Backward-compat shim over brain.snapshot.

v0.2 用 `Brain` 数据类 + `load()` 函数。v0.3 改用 immutable `Snapshot` + `capture()`。

这个文件保留 v0.2 的 API，让旧代码（包括 tests）继续工作。
新代码请直接用 `brain.snapshot.capture()`。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

from brain.snapshot import Snapshot, capture


@dataclass
class Brain:
    """v0.2 兼容 wrapper — 内部其实是 Snapshot。

    新增字段：user（用户画像，v0.3 起独立成 USER.md）
    """
    soul: str = ""
    memory: str = ""        # 兼容 v0.2 — MEMORY.md 内容（join 后的字符串）
    user: str = ""          # 新增 — USER.md 内容
    preferences: Dict[str, Any] = None
    root: Path = None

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

    @classmethod
    def from_snapshot(cls, snap: Snapshot) -> "Brain":
        return cls(
            soul=snap.soul,
            memory=snap.memory_text,
            user=snap.user_text,
            preferences=dict(snap.preferences),
            root=snap.root,
        )


def load(root: Optional[Path] = None) -> Brain:
    """v0.2 兼容入口。等价于 `Brain.from_snapshot(capture(root))`。"""
    if root is None:
        root = Path(__file__).resolve().parent.parent
    return Brain.from_snapshot(capture(root))


__all__ = ["Brain", "load"]
