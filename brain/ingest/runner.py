"""CLI runner — 把 extract + apply 串起来，给 decide.py 调用。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from brain.ingest.apply import apply
from brain.ingest.extractor import extract
from brain.providers import BuiltinProvider


def run_ingest(args: argparse.Namespace) -> int:
    """CLI 入口：decide.py ingest [--from FILE] [--model M] [--dry-run] [--auto-accept N]"""

    root = Path(__file__).resolve().parent.parent.parent

    # 1. 读对话
    if args.from_file:
        dialogue = Path(args.from_file).read_text(encoding="utf-8")
    else:
        print("[粘贴对话内容，结束后按 Ctrl-D（macOS/Linux）或 Ctrl-Z+Enter（Windows）]",
              file=sys.stderr)
        dialogue = sys.stdin.read()

    if not dialogue.strip():
        print("[!] 空对话，退出", file=sys.stderr)
        return 1

    # 2. 提取候选
    model = "stub" if args.dry_run else args.model
    print(f"[ingest] 调用 {model} 提取候选...", file=sys.stderr)
    try:
        candidates = extract(dialogue, model=model)
    except RuntimeError as e:
        print(f"[!] extractor 失败：{e}", file=sys.stderr)
        return 2

    print(f"[ingest] 得到 {len(candidates)} 条候选", file=sys.stderr)

    # 3. 交互式 apply
    provider = BuiltinProvider(root)
    report = apply(
        candidates,
        provider,
        auto_accept_threshold=args.auto_accept,
    )

    return 0 if report.errors == [] else 1


__all__ = ["run_ingest"]
