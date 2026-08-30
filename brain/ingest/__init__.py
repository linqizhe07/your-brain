"""ingest — 从对话提取候选记忆，apply 到 USER.md / MEMORY.md。

入口：run_ingest(args) by decide.py。
"""

from brain.ingest.runner import run_ingest

__all__ = ["run_ingest"]
