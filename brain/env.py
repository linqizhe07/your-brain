"""Environment hints — 自动注入到 system prompt 的环境信息。

模仿 hermes-agent/agent/prompt_builder.py 的 build_environment_hints()。
不是绝对必要，但能让 body (LLM) 知道：现在几月几号、谁在跑、平台是啥。
"""

from __future__ import annotations

import getpass
import platform
from datetime import datetime


def build() -> str:
    """返回当前环境的一段简短 markdown。"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M %A")
    try:
        user = getpass.getuser()
    except Exception:
        user = "unknown"

    return (
        "# 环境提示\n"
        f"- 当前时间：{now}\n"
        f"- 用户：{user}\n"
        f"- 平台：{platform.system()} {platform.release()}\n"
    )


__all__ = ["build"]
