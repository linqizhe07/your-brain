"""跨平台文件锁 — fcntl on Unix, msvcrt on Windows.

抄自 hermes-agent/tools/memory_tool.py:_file_lock，做了一些简化。

设计：
- 锁文件单独存（<path>.lock 后缀），数据文件可独立 atomic replace
- 没有 fcntl 也没有 msvcrt 时降级为 no-op（无锁），避免硬失败
- contextmanager 保证异常路径下也能释放
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

logger = logging.getLogger(__name__)

# Platform locking primitives — None on platforms that don't have them
_fcntl = None
_msvcrt = None
try:
    import fcntl as _fcntl  # type: ignore
except ImportError:
    try:
        import msvcrt as _msvcrt  # type: ignore
    except ImportError:
        pass


@contextmanager
def file_lock(path: Path) -> Iterator[None]:
    """获取 path 的独占锁。

    使用方式：
        with file_lock(path):
            data = path.read_text()
            ... modify ...
            atomic_write(path, new_data)

    锁是 advisory 的 — 不强制阻止 read，但防止两个 with 块同时进入。
    """
    lock_path = path.with_suffix(path.suffix + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)

    # 没有锁原语：直接 yield，但记录一次
    if _fcntl is None and _msvcrt is None:
        logger.debug("file_lock(%s): no locking primitive available, running unlocked", path)
        yield
        return

    # msvcrt 需要锁文件至少有 1 字节
    if _msvcrt is not None and (not lock_path.exists() or lock_path.stat().st_size == 0):
        lock_path.write_text(" ", encoding="utf-8")

    mode = "r+" if _msvcrt is not None else "a+"
    fd = open(lock_path, mode)
    try:
        if _fcntl is not None:
            _fcntl.flock(fd, _fcntl.LOCK_EX)
        elif _msvcrt is not None:
            fd.seek(0)
            _msvcrt.locking(fd.fileno(), _msvcrt.LK_LOCK, 1)
        yield
    finally:
        if _fcntl is not None:
            try:
                _fcntl.flock(fd, _fcntl.LOCK_UN)
            except OSError:
                pass
        elif _msvcrt is not None:
            try:
                fd.seek(0)
                _msvcrt.locking(fd.fileno(), _msvcrt.LK_UNLCK, 1)
            except (OSError, IOError):
                pass
        fd.close()


__all__ = ["file_lock"]
