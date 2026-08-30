"""Memory provider abstraction.

Mirrors hermes-agent/agent/memory_provider.py 的设计思路，但简化了：
- v0.3 没有 long-running session，去掉 prefetch / sync_turn / on_turn_start 等 hook
- 只保留 system_prompt_block + write_entry 这两个核心动作
- 内置 builtin provider，留 abstract base 给未来扩展（Honcho / Mem0 等）
"""

from brain.providers.base import MemoryProvider
from brain.providers.builtin import BuiltinProvider

__all__ = ["MemoryProvider", "BuiltinProvider"]
