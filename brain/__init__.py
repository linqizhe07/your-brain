"""your-brain — encapsulated decision layer.

Brain 不调用 LLM。它读 SOUL / preferences / memory / skills，
组装出 system_prompt + user_prompt，你拷贝到任何 LLM 即可。

LLM 是 body，这个目录是 brain。
"""

__version__ = "0.3.0"
