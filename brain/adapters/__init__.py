"""Adapters — 把 brain 状态导出到各个 body 的原生格式。

设计原则：单向 —— brain → body，永不从 body 读回。
这样 body（Hermes / Claude / GPT）的版本变化不影响 brain。

入口：run_export(args)，被 decide.py 调用。
"""

from brain.adapters.runner import run_export
from brain.adapters.base import Adapter

__all__ = ["run_export", "Adapter"]
