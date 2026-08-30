"""Abstract Adapter — brain → body 的翻译器。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import List

from brain.snapshot import Snapshot


@dataclass
class ExportResult:
    target: str
    files_written: List[str]
    summary: str
    dry_run: bool = False

    def __str__(self) -> str:
        prefix = "[dry-run] " if self.dry_run else ""
        out = [f"{prefix}exported to {self.target}: {self.summary}"]
        for p in self.files_written:
            out.append(f"  - {p}")
        return "\n".join(out)


class Adapter(ABC):
    """所有 body adapter 的基类。"""

    name: str = ""

    @abstractmethod
    def export(self, snapshot: Snapshot, *, dry_run: bool = False) -> ExportResult:
        """把 snapshot 翻译并写到目标 body 的位置。

        dry_run=True 时不实际写入，但 ExportResult.files_written 显示会写什么。
        """


__all__ = ["Adapter", "ExportResult"]
