"""Raw prompt adapter — 输出纯文本 system + user prompt 到文件或 stdout。

等价于 v0.2 的 decide.py 行为，但走 Adapter 抽象。
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from brain.adapters.base import Adapter, ExportResult
from brain.atomic import atomic_write
from brain.env import build as build_env
from brain.prompt import assemble
from brain.snapshot import Snapshot


class RawPromptAdapter(Adapter):
    name = "raw-prompt"

    def __init__(self, situation: str = "<situation here>", out_path: Optional[Path] = None):
        self.situation = situation
        self.out_path = out_path

    def export(self, snapshot: Snapshot, *, dry_run: bool = False) -> ExportResult:
        instr = assemble(snapshot, situation=self.situation, env_hints=build_env())
        body = (
            "=" * 60 + "\n"
            "SYSTEM PROMPT\n"
            + "=" * 60 + "\n"
            + instr.system_prompt + "\n\n"
            + "=" * 60 + "\n"
            "USER PROMPT\n"
            + "=" * 60 + "\n"
            + instr.user_prompt + "\n"
        )

        if self.out_path is None:
            if not dry_run:
                sys.stdout.write(body)
            return ExportResult(
                target=self.name,
                files_written=["<stdout>"],
                summary=f"{len(body)} chars to stdout",
                dry_run=dry_run,
            )

        if not dry_run:
            atomic_write(self.out_path, body)
        return ExportResult(
            target=self.name,
            files_written=[str(self.out_path)],
            summary=f"{len(body)} chars",
            dry_run=dry_run,
        )


__all__ = ["RawPromptAdapter"]
