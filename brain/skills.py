"""Skills loader — 可选的"场景能力"模块。

每个 skill 是一个目录：skills/{domain}/{name}/SKILL.md
格式：YAML frontmatter + markdown body，与 hermes-agent 兼容。

例子：
    skills/communication/email-reply/SKILL.md
    skills/work/code-review/SKILL.md

CLI 用法：python decide.py --skill email-reply "..."
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import yaml

from brain.security import scan


FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)


@dataclass
class Skill:
    name: str
    domain: str
    description: str
    body: str
    path: Path
    metadata: Dict = None

    def as_prompt_section(self) -> str:
        """渲染成 system prompt 的一段。"""
        return f"## Skill: {self.name}\n\n{self.body.strip()}"


def _parse(skill_md_path: Path, domain: str) -> Optional[Skill]:
    if not skill_md_path.exists():
        return None
    raw = scan(skill_md_path.read_text(encoding="utf-8"), skill_md_path.name)
    if raw.startswith("[BLOCKED"):
        return None

    m = FRONTMATTER_RE.match(raw)
    if not m:
        # 没有 frontmatter——也接受，把整个文件当 body
        return Skill(
            name=skill_md_path.parent.name,
            domain=domain,
            description="",
            body=raw,
            path=skill_md_path,
            metadata={},
        )

    fm_text, body = m.group(1), m.group(2)
    try:
        fm = yaml.safe_load(fm_text) or {}
    except yaml.YAMLError:
        fm = {}

    return Skill(
        name=fm.get("name") or skill_md_path.parent.name,
        domain=domain,
        description=fm.get("description", ""),
        body=body,
        path=skill_md_path,
        metadata=fm,
    )


def discover(skills_root: Path) -> List[Skill]:
    """扫描 skills/ 目录，返回所有可用 skill。"""
    if not skills_root.exists():
        return []
    found: List[Skill] = []
    # 结构：skills/<domain>/<name>/SKILL.md
    for domain_dir in skills_root.iterdir():
        if not domain_dir.is_dir() or domain_dir.name.startswith("."):
            continue
        for skill_dir in domain_dir.iterdir():
            if not skill_dir.is_dir() or skill_dir.name.startswith("."):
                continue
            sk = _parse(skill_dir / "SKILL.md", domain_dir.name)
            if sk is not None:
                found.append(sk)
    return found


def find(skills_root: Path, name: str) -> Optional[Skill]:
    """按 name 找一个 skill。"""
    for sk in discover(skills_root):
        if sk.name == name:
            return sk
    return None


def index(skills_root: Path) -> str:
    """渲染所有 skill 的简要索引（system prompt 的"能力清单"段）。"""
    sks = discover(skills_root)
    if not sks:
        return ""
    lines = ["# 可用能力（仅作背景知识，激活的能力会单独详述）"]
    by_domain: Dict[str, List[Skill]] = {}
    for sk in sks:
        by_domain.setdefault(sk.domain, []).append(sk)
    for domain, items in sorted(by_domain.items()):
        lines.append(f"\n## {domain}")
        for sk in items:
            desc = sk.description or "(无描述)"
            lines.append(f"- **{sk.name}** — {desc}")
    return "\n".join(lines)


__all__ = ["Skill", "discover", "find", "index"]
