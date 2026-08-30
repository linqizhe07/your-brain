"""Prompt assembler — 把 brain 的各部分组装成给 body (LLM) 的指令。

Stateless：所有函数只接受数据、返回字符串，不读文件、不调网络。
v0.3 起接受 Snapshot 而非 Brain（也兼容 Brain，因为 Brain 有同名属性）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Union

import yaml

from brain.loader import Brain
from brain.skills import Skill
from brain.snapshot import Snapshot


@dataclass
class Instruction:
    """Brain 的输出。拷贝到任何 LLM 的对应字段。"""
    system_prompt: str
    user_prompt: str

    def to_dict(self) -> dict:
        return {"system_prompt": self.system_prompt, "user_prompt": self.user_prompt}


def _yaml_block(value) -> str:
    if not value:
        return "(空)"
    return yaml.dump(value, allow_unicode=True, sort_keys=False).strip()


def _user_section(brain: Union[Brain, Snapshot]) -> str:
    """渲染 USER.md 段（v0.3 新增）。兼容 Brain.user 和 Snapshot.user_text。"""
    if isinstance(brain, Snapshot):
        if not brain.user_entries:
            return ""
        body = "\n".join(f"- {e}" for e in brain.user_entries)
    else:
        if not getattr(brain, "user", ""):
            return ""
        body = brain.user.strip()
    return f"# USER — 关于本人的画像（偏好/风格/习惯/红线）\n{body}"


def _memory_section(brain: Union[Brain, Snapshot]) -> str:
    """渲染 MEMORY.md 段。"""
    if isinstance(brain, Snapshot):
        if not brain.memory_entries:
            return ""
        body = "\n".join(f"- {e}" for e in brain.memory_entries)
    else:
        if not brain.memory:
            return ""
        body = brain.memory.strip()
    return f"# MEMORY — 环境 / 项目 / 关键人物笔记\n{body}"


def assemble(
    brain: Union[Brain, Snapshot],
    situation: str,
    *,
    context: str = "",
    skill: Optional[Skill] = None,
    skills_index: str = "",
    env_hints: str = "",
) -> Instruction:
    """组装 system + user prompt。

    顺序固定（前面的优先级高）：
      1. 身份开场（name + one_liner）
      2. 环境提示（时间/平台/用户）
      3. SOUL — 身份层（手写、几乎不变）
      4. USER — 用户画像（可演化，v0.3 新增）
      5. MEMORY — 环境/项目笔记（可演化）
      6. Hard rules / defaults / red lines（结构化）
      7. （可选）激活的 skill
      8. （可选）skill 索引
      9. 任务说明
    """
    name = brain.name
    one_liner = brain.one_liner

    sections = []
    sections.append(f"你是 {name} 的代理人，代表他/她回应。")
    if one_liner:
        sections.append(one_liner)

    if env_hints:
        sections.append(env_hints.strip())

    if brain.soul:
        sections.append("# SOUL — 你是谁、怎么表达\n" + brain.soul.strip())

    # v0.3 新增：USER 段
    user_sec = _user_section(brain)
    if user_sec:
        sections.append(user_sec)

    # MEMORY 段
    mem_sec = _memory_section(brain)
    if mem_sec:
        sections.append(mem_sec)

    sections.append(
        "# Hard Rules（绝对不能违反）\n" + _yaml_block(brain.hard_rules)
    )
    sections.append(
        "# Defaults\n" + _yaml_block(brain.defaults)
    )
    sections.append(
        "# Red Lines（触碰即停止，明确告诉用户）\n" + _yaml_block(brain.red_lines)
    )

    if skill is not None:
        sections.append(
            f"# 当前激活的能力（{skill.domain}/{skill.name}）\n"
            + skill.body.strip()
        )

    if skills_index:
        sections.append(skills_index.strip())

    sections.append(
        "# 任务\n"
        "按上述 SOUL / USER / MEMORY / rules / 当前能力处理用户的请求。\n"
        f"不要解释你是 AI。直接以 {name} 的口吻和判断标准回应。\n"
        "如果情境触碰 red lines，明确说「这个我不做，需要本人决定」。"
    )

    system_prompt = "\n\n".join(s for s in sections if s.strip())

    user_prompt = situation
    if context:
        user_prompt = f"{situation}\n\n[额外 context]\n{context}"

    return Instruction(system_prompt=system_prompt.strip(), user_prompt=user_prompt.strip())


__all__ = ["Instruction", "assemble"]
