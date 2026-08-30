"""CLI runner — 给 decide.py export 子命令调用。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from brain.adapters.hermes import HermesAdapter
from brain.adapters.raw_prompt import RawPromptAdapter
from brain.snapshot import capture


def run_export(args: argparse.Namespace) -> int:
    root = Path(__file__).resolve().parent.parent.parent
    snap = capture(root)

    if args.target == "raw-prompt":
        adapter = RawPromptAdapter()
    elif args.target == "hermes":
        adapter = HermesAdapter()
    else:
        print(f"[!] 未知 target: {args.target}", file=sys.stderr)
        return 2

    try:
        result = adapter.export(snap, dry_run=args.dry_run)
    except Exception as e:
        print(f"[!] export 失败：{e}", file=sys.stderr)
        return 2

    print(result)
    return 0


__all__ = ["run_export"]
