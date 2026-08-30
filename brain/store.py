"""Entry-based memory store for USER.md / MEMORY.md.

抄自 hermes-agent/tools/memory_tool.py:MemoryStore，去掉 frozen snapshot
（搬到 snapshot.py 单独管）和 system prompt 注入逻辑（搬到 prompt.py）。

只负责一件事：把 USER.md / MEMORY.md 视为"用 § 分隔的条目列表"，
提供 add / replace / remove / read 四种操作。
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from brain.atomic import atomic_write
from brain.limits import check as check_limit
from brain.locking import file_lock
from brain.security import scan

ENTRY_DELIMITER = "\n§\n"


# ---------------------------------------------------------------------------
# 内部纯函数 — 不碰文件

def parse_entries(text: str) -> List[str]:
    """把 §-分隔的文本解析成条目列表。空条目过滤掉。"""
    if not text.strip():
        return []
    parts = text.split(ENTRY_DELIMITER)
    return [p.strip() for p in parts if p.strip()]


def serialize_entries(entries: List[str]) -> str:
    """把条目列表序列化成 §-分隔的文本。"""
    return ENTRY_DELIMITER.join(e.strip() for e in entries if e.strip())


def find_entry_index(entries: List[str], substring: str) -> int:
    """按短唯一子串找条目下标。找不到返回 -1，多个匹配返回 -2。

    设计：模仿 Hermes 的"短唯一子串"——比 ID 更人性化。
    """
    matches = [i for i, e in enumerate(entries) if substring in e]
    if len(matches) == 0:
        return -1
    if len(matches) > 1:
        return -2
    return matches[0]


# ---------------------------------------------------------------------------
# MemoryStore — 操作 USER.md / MEMORY.md 的接口


class StoreError(Exception):
    """Store-layer 操作错误。"""


class MemoryStore:
    """一个 MemoryStore 实例同时管 USER.md + MEMORY.md（在同一 root 下）。"""

    FILES = {"user": "USER.md", "memory": "MEMORY.md"}

    def __init__(self, root: Path):
        self.root = Path(root)

    # -- path helpers --------------------------------------------------------

    def path(self, target: str) -> Path:
        if target not in self.FILES:
            raise ValueError(f"unknown target: {target!r}")
        return self.root / self.FILES[target]

    # -- read ----------------------------------------------------------------

    def read_raw(self, target: str) -> str:
        """读 target 文件的原始文本（经过 injection 扫描）。"""
        p = self.path(target)
        if not p.exists():
            return ""
        raw = p.read_text(encoding="utf-8")
        return scan(raw, p.name)

    def read_entries(self, target: str) -> List[str]:
        """读 target 的条目列表。"""
        raw = self.read_raw(target)
        if raw.startswith("[BLOCKED"):
            # 整个文件被 security 拦了 — 视为空（不传播污染）
            return []
        return parse_entries(raw)

    # -- write actions（atomic + locked）------------------------------------

    def add(self, target: str, content: str) -> None:
        """添加新条目。已存在的内容自动去重。"""
        content = content.strip()
        if not content:
            return

        # 写入前扫一遍 — 拒绝 injection 内容进 store
        scanned = scan(content, f"{target} entry")
        if scanned.startswith("[BLOCKED"):
            raise StoreError(f"拒绝写入：内容触发 injection 检测。\n{scanned}")

        with file_lock(self.path(target)):
            entries = self.read_entries(target)
            if content in entries:
                return  # dedup
            entries.append(content)
            new_text = serialize_entries(entries)
            check_limit(target, new_text)
            atomic_write(self.path(target), new_text)

    def replace(self, target: str, old_substring: str, new_content: str) -> None:
        """按短唯一子串定位旧条目，整条替换为 new_content。"""
        new_content = new_content.strip()
        if not new_content:
            raise StoreError("new_content 不能为空")

        scanned = scan(new_content, f"{target} entry")
        if scanned.startswith("[BLOCKED"):
            raise StoreError(f"拒绝写入：内容触发 injection 检测。\n{scanned}")

        with file_lock(self.path(target)):
            entries = self.read_entries(target)
            idx = find_entry_index(entries, old_substring)
            if idx == -1:
                raise StoreError(f"没找到包含 {old_substring!r} 的条目")
            if idx == -2:
                raise StoreError(
                    f"{old_substring!r} 匹配多条 — 用更长更唯一的子串"
                )
            entries[idx] = new_content
            new_text = serialize_entries(entries)
            check_limit(target, new_text)
            atomic_write(self.path(target), new_text)

    def remove(self, target: str, old_substring: str) -> None:
        """按短唯一子串定位条目并删除。"""
        with file_lock(self.path(target)):
            entries = self.read_entries(target)
            idx = find_entry_index(entries, old_substring)
            if idx == -1:
                raise StoreError(f"没找到包含 {old_substring!r} 的条目")
            if idx == -2:
                raise StoreError(
                    f"{old_substring!r} 匹配多条 — 用更长更唯一的子串"
                )
            del entries[idx]
            new_text = serialize_entries(entries)
            atomic_write(self.path(target), new_text)


__all__ = [
    "ENTRY_DELIMITER",
    "MemoryStore",
    "StoreError",
    "parse_entries",
    "serialize_entries",
    "find_entry_index",
]
