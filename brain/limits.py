"""字符上限 — 强制 USER.md / MEMORY.md / SOUL.md 不无限膨胀。

用字符不用 token —— 模型无关。
超限不自动截断 —— 抛 LimitExceeded，让用户做"留哪条"的决定。
"""

from __future__ import annotations

# 上限值参考 hermes 的 MemoryStore 默认值，稍微调宽
USER_CHAR_LIMIT = 1500       # 用户画像 — 偏好/风格/习惯
MEMORY_CHAR_LIMIT = 2500     # 环境/项目笔记
SOUL_CHAR_LIMIT = 4000       # 身份层 — 比 USER 大但仍有限

LIMITS = {
    "user": USER_CHAR_LIMIT,
    "memory": MEMORY_CHAR_LIMIT,
    "soul": SOUL_CHAR_LIMIT,
}


class LimitExceeded(Exception):
    """当 USER/MEMORY/SOUL 文件超过字符上限时抛出。

    设计：不自动截断 — 让用户决定保留哪条。
    """

    def __init__(self, target: str, current: int, limit: int):
        self.target = target
        self.current = current
        self.limit = limit
        super().__init__(
            f"{target.upper()}.md 超过 {limit} 字符（当前 {current}）。"
            f"压缩或归档旧条目后再写入。"
        )


def check(target: str, content: str) -> None:
    """检查 target ('user'/'memory'/'soul') 的内容是否超限。

    超限抛 LimitExceeded，不超限返回 None。
    """
    if target not in LIMITS:
        raise ValueError(f"unknown target: {target!r}, expected one of {list(LIMITS)}")
    n = len(content)
    if n > LIMITS[target]:
        raise LimitExceeded(target, n, LIMITS[target])


def remaining(target: str, content: str) -> int:
    """返回 target 还能容纳多少字符。可能是负数（已超限）。"""
    return LIMITS[target] - len(content)


__all__ = [
    "USER_CHAR_LIMIT",
    "MEMORY_CHAR_LIMIT",
    "SOUL_CHAR_LIMIT",
    "LIMITS",
    "LimitExceeded",
    "check",
    "remaining",
]
