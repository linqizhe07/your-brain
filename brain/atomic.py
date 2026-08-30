"""崩溃安全的文件写入 — 先写临时文件再 os.replace。

抄自 hermes-agent 的 utils.atomic_replace。
对你的 USER.md / MEMORY.md / SOUL.md 必备 — 写一半崩了不会丢数据。

为什么不用 path.write_text：
- write_text 中途崩了，文件可能只有半截内容
- atomic_write 中途崩了，原文件完全不动
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path


def atomic_write(path: Path, content: str, *, encoding: str = "utf-8") -> None:
    """原子写入 — 进程崩了也不会留下半截文件。

    步骤：
      1. 在 path 同目录写临时文件（同目录必须保证在同一文件系统，
         否则 os.replace 跨 fs 时会失败）
      2. fsync 确保数据落盘
      3. os.replace 原子替换（POSIX 和 Windows 都保证原子）
    """
    path.parent.mkdir(parents=True, exist_ok=True)

    fd, tmp_str = tempfile.mkstemp(
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    tmp = Path(tmp_str)
    try:
        with os.fdopen(fd, "w", encoding=encoding) as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        # 包括 KeyboardInterrupt — 清理临时文件
        try:
            tmp.unlink()
        except (OSError, FileNotFoundError):
            pass
        raise


def atomic_write_bytes(path: Path, content: bytes) -> None:
    """字节版 atomic_write。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_str = tempfile.mkstemp(
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    tmp = Path(tmp_str)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            tmp.unlink()
        except (OSError, FileNotFoundError):
            pass
        raise


__all__ = ["atomic_write", "atomic_write_bytes"]
