"""Interactive apply of memory candidates to USER.md / MEMORY.md.

设计：默认 interactive，每条候选都问 y/n。
可选 --auto-accept N：confidence ≥ N 自动接受。
低 confidence 永远手动确认（防止半信半疑的事实污染 brain）。
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import List, Optional, TextIO

from brain.ingest.extractor import MemoryCandidate
from brain.providers import MemoryProvider
from brain.store import StoreError
from brain.limits import LimitExceeded


@dataclass
class ApplyReport:
    accepted: int = 0
    rejected: int = 0
    skipped: int = 0  # 因 limit / store error 写不进去
    errors: list = None

    def __post_init__(self):
        if self.errors is None:
            self.errors = []

    def summary(self) -> str:
        return (
            f"接受: {self.accepted}  拒绝: {self.rejected}  "
            f"跳过(错误): {self.skipped}"
        )


def _format_candidate(c: MemoryCandidate, idx: int, total: int) -> str:
    return (
        f"\n[{idx}/{total}] target={c.target.upper()} confidence={c.confidence:.2f}\n"
        f"  内容: {c.content}\n"
        f"  来源: {c.source_snippet or '(无)'}"
    )


def apply(
    candidates: List[MemoryCandidate],
    provider: MemoryProvider,
    *,
    auto_accept_threshold: Optional[float] = None,
    input_stream: Optional[TextIO] = None,
    output_stream: Optional[TextIO] = None,
    non_interactive_default: str = "n",
) -> ApplyReport:
    """对每条候选交互式决定 accept / reject。

    Args:
        candidates: extractor 输出的候选列表
        provider: 用于写入的 MemoryProvider（通常是 BuiltinProvider）
        auto_accept_threshold: confidence ≥ 该值自动接受，None = 全部交互
        input_stream: 默认 sys.stdin；测试时可注入
        output_stream: 默认 sys.stdout
        non_interactive_default: 输入流关闭时的默认选择（'y'/'n'）

    Returns:
        ApplyReport(accepted, rejected, skipped, errors)
    """
    inp = input_stream or sys.stdin
    out = output_stream or sys.stdout
    report = ApplyReport()

    if not candidates:
        print("(没有候选)", file=out)
        return report

    total = len(candidates)
    for i, cand in enumerate(candidates, 1):
        print(_format_candidate(cand, i, total), file=out)

        # 决定是 auto-accept 还是问用户
        if auto_accept_threshold is not None and cand.confidence >= auto_accept_threshold:
            choice = "y"
            print(f"  → 自动接受（≥ {auto_accept_threshold}）", file=out)
        else:
            print("  接受 (y) / 拒绝 (n) / 跳过 (s) [y/n/s]: ", file=out, end="")
            out.flush()
            try:
                choice = inp.readline().strip().lower() or non_interactive_default
            except (KeyboardInterrupt, EOFError):
                print("\n[中断]", file=out)
                break

        if choice in ("y", "yes"):
            try:
                provider.add(cand.target, cand.content)
                report.accepted += 1
                print(f"  ✓ 写入 {cand.target.upper()}.md", file=out)
            except (StoreError, LimitExceeded) as e:
                report.skipped += 1
                report.errors.append(str(e))
                print(f"  ✗ 写入失败：{e}", file=out)
        elif choice in ("s", "skip"):
            report.skipped += 1
            print("  ⊘ 跳过", file=out)
        else:
            report.rejected += 1
            print("  ✗ 拒绝", file=out)

    print(f"\n{report.summary()}", file=out)
    return report


__all__ = ["ApplyReport", "apply"]
