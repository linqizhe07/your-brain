"""Built-in memory provider — 用本地 USER.md / MEMORY.md。

总是激活，不可关闭。对应 hermes 的 BuiltinMemoryProvider。
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from brain.providers.base import MemoryProvider
from brain.store import MemoryStore


class BuiltinProvider(MemoryProvider):
    name = "builtin"

    def __init__(self, root: Path):
        self.root = Path(root)
        self.store = MemoryStore(self.root)

    # -- Prompt 贡献 ---------------------------------------------------------

    def user_block(self) -> str:
        entries = self.store.read_entries("user")
        if not entries:
            return ""
        body = "\n".join(f"- {e}" for e in entries)
        return f"# USER — 你对用户本人的画像\n{body}"

    def memory_block(self) -> str:
        entries = self.store.read_entries("memory")
        if not entries:
            return ""
        body = "\n".join(f"- {e}" for e in entries)
        return f"# MEMORY — 环境 / 项目 / 关键人物笔记\n{body}"

    # -- 写入（delegate 给 MemoryStore，它已经做了锁 + atomic + 限制） ----

    def add(self, target: str, content: str) -> None:
        self.store.add(target, content)

    def replace(self, target: str, old_substring: str, new_content: str) -> None:
        self.store.replace(target, old_substring, new_content)

    def remove(self, target: str, old_substring: str) -> None:
        self.store.remove(target, old_substring)

    def list_entries(self, target: str) -> List[str]:
        return self.store.read_entries(target)


__all__ = ["BuiltinProvider"]
