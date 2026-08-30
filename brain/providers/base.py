"""Abstract MemoryProvider.

简化版的 hermes MemoryProvider —— 只保留 v0.3 真正需要的接口。
未来加 Honcho / Mem0 等 external provider 时实现这个接口即可。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List


class MemoryProvider(ABC):
    """所有 memory provider 的基类。

    一个 brain 实例可挂多个 provider（v0.3 暂时只挂一个 builtin），
    每个 provider 贡献一段 system prompt + 自己的写入逻辑。
    """

    name: str = ""

    # -- Prompt 贡献 ---------------------------------------------------------

    @abstractmethod
    def user_block(self) -> str:
        """渲染成 system prompt 中"用户画像"那段（markdown）。"""

    @abstractmethod
    def memory_block(self) -> str:
        """渲染成 system prompt 中"环境/项目记忆"那段（markdown）。"""

    # -- 写入操作 ------------------------------------------------------------

    @abstractmethod
    def add(self, target: str, content: str) -> None:
        """添加一条记忆。target ∈ {'user', 'memory'}。"""

    @abstractmethod
    def replace(self, target: str, old_substring: str, new_content: str) -> None:
        """按短唯一子串定位旧条目，整条替换。"""

    @abstractmethod
    def remove(self, target: str, old_substring: str) -> None:
        """按短唯一子串删除条目。"""

    # -- 读 ------------------------------------------------------------------

    @abstractmethod
    def list_entries(self, target: str) -> List[str]:
        """返回 target 的所有条目（按存储顺序）。"""


__all__ = ["MemoryProvider"]
