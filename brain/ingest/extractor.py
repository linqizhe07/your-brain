"""Extract memory candidates from a dialogue.

调 auxiliary LLM（默认 Claude Haiku）从一段对话提取应该记住的事实。

设计：
- LLM 调用是 pluggable —— 通过 LLMClient 抽象，方便换 provider 或 mock
- 支持 dry-run（stub extractor）—— 用于测试和不联网场景
- 返回 List[MemoryCandidate]，每条带 confidence 和 source_snippet
- 输出 JSON 强约束 —— 解析失败时退化为返回空列表（不抛异常崩溃）
"""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, asdict
from typing import List, Optional, Protocol

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 数据类型

@dataclass
class MemoryCandidate:
    target: str          # "user" or "memory"
    content: str         # 提取的事实（≤200 chars）
    confidence: float    # 0.0 - 1.0
    source_snippet: str  # 从对话哪段推出来的（≤120 chars）

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------------------
# Extractor prompt — 改自 hermes 的 MEMORY_SCHEMA description，针对 ingest 场景调整

_EXTRACTION_PROMPT_TEMPLATE = """\
你的任务：从一段用户和 LLM 的对话中，提取**值得长期记住的事实**。

两类目标：
1. USER（关于用户）：偏好、风格、习惯、人际关系、价值观、不要做的事
   例："用户偏好中文回复"、"用户和导师 X 关系正式"、"用户不喜欢被建议清单轰炸"
2. MEMORY（关于项目/环境/工具）：项目结构、工具配置、踩过的坑、关键人物的具体信息
   例："项目用 Python 3.11"、"导师邮箱：x@y.com"、"开发机是 macOS Apple Silicon"

排除：
- 临时任务状态（"用户今天在改 PR"）
- 一次性事件（"昨天加班"）
- 显而易见的常识（"用户会说英语"）
- 模糊的描述（"用户挺友善的"）

输出**严格 JSON 数组**，每条对象的字段：
- target: "user" 或 "memory"
- content: 一句话事实，≤ 200 字符
- confidence: 0.0-1.0（0.9 = 对话明确陈述；0.6 = 合理推断；< 0.5 别输出）
- source_snippet: 引用对话原文一小段，≤ 120 字符

没有值得记的事实就返回 []。
只输出 JSON 数组，不要任何解释、不要 ```json 围栏。

对话：
<<<
__DIALOGUE__
>>>
"""


def build_extraction_prompt(dialogue: str) -> str:
    """构造给 LLM 的提取 prompt。用 replace 而非 format 避免和 JSON 大括号冲突。"""
    return _EXTRACTION_PROMPT_TEMPLATE.replace("__DIALOGUE__", dialogue)


# 保留旧名字给可能引用的外部代码
EXTRACTION_PROMPT = _EXTRACTION_PROMPT_TEMPLATE


# ---------------------------------------------------------------------------
# LLM client 抽象

class LLMClient(Protocol):
    def complete(self, prompt: str, *, model: str, max_tokens: int = 2000) -> str:
        """同步调用 LLM，返回纯文本响应。"""
        ...


class AnthropicClient:
    """Anthropic Claude 客户端。需要 ANTHROPIC_API_KEY 环境变量。"""

    def __init__(self):
        try:
            import anthropic  # type: ignore
        except ImportError as e:
            raise RuntimeError(
                "缺少 anthropic 包。运行：pip install anthropic"
            ) from e
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("缺少 ANTHROPIC_API_KEY 环境变量")
        self._client = anthropic.Anthropic(api_key=api_key)

    def complete(self, prompt: str, *, model: str, max_tokens: int = 2000) -> str:
        resp = self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        # Anthropic 返回是 list of content blocks
        return "".join(b.text for b in resp.content if hasattr(b, "text"))


class StubClient:
    """测试用 stub —— 不调网络，按对话关键词产生假候选。

    确定性输出，便于 unit test 断言。
    """

    def complete(self, prompt: str, *, model: str = "stub", max_tokens: int = 2000) -> str:
        # 从 prompt 里抓 dialogue（<<< ... >>>之间）
        m = re.search(r"<<<\n(.*?)\n>>>", prompt, re.DOTALL)
        dialogue = m.group(1) if m else ""

        candidates = []
        if "中文" in dialogue or "Chinese" in dialogue.lower():
            candidates.append({
                "target": "user",
                "content": "用户偏好中文回复。",
                "confidence": 0.9,
                "source_snippet": "[stub] 检测到中文偏好",
            })
        if "python" in dialogue.lower():
            candidates.append({
                "target": "memory",
                "content": "项目使用 Python。",
                "confidence": 0.8,
                "source_snippet": "[stub] 检测到 Python 提及",
            })
        return json.dumps(candidates, ensure_ascii=False)


# ---------------------------------------------------------------------------
# 顶层 extract 函数

def _parse_json_array(text: str) -> List[dict]:
    """从 LLM 输出解析 JSON 数组。容错处理 ```json fence。"""
    text = text.strip()
    # 去掉可能的 markdown fence
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        logger.warning("LLM 输出不是合法 JSON：%s", e)
        return []

    if not isinstance(data, list):
        logger.warning("LLM 输出不是数组：%r", type(data))
        return []

    return data


def extract(
    dialogue: str,
    *,
    client: Optional[LLMClient] = None,
    model: str = "claude-haiku-4-5",
) -> List[MemoryCandidate]:
    """从 dialogue 提取候选记忆。

    Args:
        dialogue: 用户和 LLM 的完整对话文本
        client: LLMClient 实例；None 时根据 model 名自动选（"stub" → StubClient）
        model: 传给 client.complete 的模型名

    Returns:
        List[MemoryCandidate]，可能为空。
    """
    if client is None:
        if model == "stub":
            client = StubClient()
        else:
            client = AnthropicClient()

    prompt = build_extraction_prompt(dialogue)
    raw = client.complete(prompt, model=model)
    data = _parse_json_array(raw)

    candidates: List[MemoryCandidate] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        try:
            target = str(item.get("target", "")).lower()
            if target not in ("user", "memory"):
                continue
            content = str(item.get("content", "")).strip()
            if not content:
                continue
            confidence = float(item.get("confidence", 0.0))
            source_snippet = str(item.get("source_snippet", "")).strip()
            candidates.append(MemoryCandidate(
                target=target,
                content=content,
                confidence=confidence,
                source_snippet=source_snippet,
            ))
        except (TypeError, ValueError) as e:
            logger.debug("跳过格式错误的候选：%s", e)
            continue

    return candidates


__all__ = [
    "MemoryCandidate",
    "LLMClient",
    "AnthropicClient",
    "StubClient",
    "extract",
    "EXTRACTION_PROMPT",
]
