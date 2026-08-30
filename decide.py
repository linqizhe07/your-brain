"""decide.py — your-brain CLI 入口。

Brain 不调用 LLM（除了 ingest 用 auxiliary）。
读 SOUL / USER / MEMORY / preferences / skills，组装出 system_prompt + user_prompt。

v0.3 起新增：
  - user / memory 子命令：管理 USER.md / MEMORY.md 的条目
  - ingest 子命令：从对话提取候选记忆（调 auxiliary LLM）
  - export 子命令：把 brain 同步到 Hermes 或其他 body

用法见 --help。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from brain import __version__
from brain.corrections import append as log_correction
from brain.env import build as build_env
from brain.prompt import assemble
from brain.providers import BuiltinProvider
from brain.skills import discover, find, index
from brain.snapshot import capture
from brain.store import StoreError
from brain.limits import LimitExceeded

ROOT = Path(__file__).resolve().parent
SKILLS_DIR = ROOT / "skills"
CORRECTIONS_LOG = ROOT / "corrections.jsonl"


# ---------------------------------------------------------------------------
# run（默认子命令 — 输出 system + user prompt）

def cmd_run(args: argparse.Namespace) -> int:
    snap = capture(ROOT)
    skill = None
    if args.skill:
        skill = find(SKILLS_DIR, args.skill)
        if skill is None:
            print(f"[!] 未找到 skill: {args.skill}", file=sys.stderr)
            print(f"    可用：{[s.name for s in discover(SKILLS_DIR)]}", file=sys.stderr)
            return 2

    instr = assemble(
        snap,
        situation=args.situation,
        context=args.context or "",
        skill=skill,
        skills_index=index(SKILLS_DIR) if args.show_index else "",
        env_hints=build_env() if not args.no_env else "",
    )

    sep = "=" * 60
    print(sep)
    print("SYSTEM PROMPT  (拷贝到 LLM 的 system / instructions 字段)")
    print(sep)
    print(instr.system_prompt)
    print()
    print(sep)
    print("USER PROMPT  (拷贝到 LLM 的对话框)")
    print(sep)
    print(instr.user_prompt)
    return 0


# ---------------------------------------------------------------------------
# user / memory — 管理 USER.md / MEMORY.md

def _provider() -> BuiltinProvider:
    return BuiltinProvider(ROOT)


def _store_cmd(target: str, args: argparse.Namespace) -> int:
    """通用：user 和 memory 子命令共享同一逻辑，只是 target 不同。"""
    prov = _provider()
    try:
        if args.action == "list":
            entries = prov.list_entries(target)
            if not entries:
                print(f"({target.upper()}.md 是空的)")
                return 0
            for i, e in enumerate(entries, 1):
                print(f"[{i}] {e}")
            return 0
        elif args.action == "add":
            prov.add(target, args.content)
            print(f"[ok] 添加到 {target.upper()}.md")
            return 0
        elif args.action == "replace":
            prov.replace(target, args.old, args.content)
            print(f"[ok] 在 {target.upper()}.md 替换了匹配 {args.old!r} 的条目")
            return 0
        elif args.action == "remove":
            prov.remove(target, args.old)
            print(f"[ok] 在 {target.upper()}.md 删除了匹配 {args.old!r} 的条目")
            return 0
    except (StoreError, LimitExceeded) as e:
        print(f"[!] {e}", file=sys.stderr)
        return 2
    return 0


def cmd_user(args: argparse.Namespace) -> int:
    return _store_cmd("user", args)


def cmd_memory(args: argparse.Namespace) -> int:
    return _store_cmd("memory", args)


# ---------------------------------------------------------------------------
# list-skills / log-correction / version

def cmd_list_skills(_: argparse.Namespace) -> int:
    sks = discover(SKILLS_DIR)
    if not sks:
        print("(没有 skill。在 skills/<domain>/<name>/SKILL.md 添加。)")
        return 0
    for sk in sks:
        print(f"  {sk.domain}/{sk.name:20s}  {sk.description}")
    return 0


def cmd_log_correction(_: argparse.Namespace) -> int:
    print("记录一条 correction（agent 错了什么 / 你期望什么）。Ctrl-C 退出。\n")
    try:
        situation = input("情境（agent 在做什么）：").strip()
        agent_output = input("agent 实际输出：").strip()
        correction = input("你期望的输出 / 改正：").strip()
        skill = input("当时用的 skill（可空）：").strip() or None
        notes = input("备注（可空）：").strip()
    except (KeyboardInterrupt, EOFError):
        print("\n[取消]")
        return 1

    log_correction(
        CORRECTIONS_LOG,
        situation=situation,
        agent_output=agent_output,
        correction=correction,
        skill=skill,
        notes=notes,
    )
    print(f"\n[已记录到 {CORRECTIONS_LOG}]")
    return 0


def cmd_version(_: argparse.Namespace) -> int:
    print(f"your-brain {__version__}")
    return 0


# ---------------------------------------------------------------------------
# ingest / export — 在 S6 / S7 里实现，先占位

def cmd_ingest(args: argparse.Namespace) -> int:
    from brain.ingest import run_ingest
    return run_ingest(args)


def cmd_export(args: argparse.Namespace) -> int:
    from brain.adapters import run_export
    return run_export(args)


# ---------------------------------------------------------------------------
# Argparse

def _add_store_subparsers(parser: argparse.ArgumentParser, target: str) -> None:
    """给 user / memory 加共享的 add/replace/remove/list 子动作。"""
    sub = parser.add_subparsers(dest="action", required=True)

    p_add = sub.add_parser("add", help=f"加一条到 {target.upper()}.md")
    p_add.add_argument("content", help="条目内容")

    p_repl = sub.add_parser("replace", help=f"替换 {target.upper()}.md 里的条目")
    p_repl.add_argument("old", help="旧条目的短唯一子串")
    p_repl.add_argument("content", help="新内容（整条替换）")

    p_rm = sub.add_parser("remove", help=f"删除 {target.upper()}.md 里的条目")
    p_rm.add_argument("old", help="要删的条目的短唯一子串")

    sub.add_parser("list", help=f"列出 {target.upper()}.md 所有条目")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="decide",
        description="your-brain v0.3 — 输出给任何 LLM body 的 instruction。",
    )
    sub = p.add_subparsers(dest="cmd")

    # run（默认）
    run_p = sub.add_parser("run", help="组装 instruction（默认）")
    run_p.add_argument("situation", nargs="?", help="情境描述；省略则从 stdin 读")
    run_p.add_argument("--skill", help="激活某个 skill（见 list-skills）")
    run_p.add_argument("--context", default="", help="额外 context")
    run_p.add_argument("--show-index", action="store_true",
                       help="在 system prompt 里附 skill 索引")
    run_p.add_argument("--no-env", action="store_true", help="不注入环境提示")
    run_p.set_defaults(func=cmd_run)

    # user
    user_p = sub.add_parser("user", help="管理 USER.md（用户画像）")
    _add_store_subparsers(user_p, "user")
    user_p.set_defaults(func=cmd_user)

    # memory
    mem_p = sub.add_parser("memory", help="管理 MEMORY.md（环境/项目笔记）")
    _add_store_subparsers(mem_p, "memory")
    mem_p.set_defaults(func=cmd_memory)

    # ingest
    ing_p = sub.add_parser("ingest", help="从对话提取候选记忆")
    ing_p.add_argument("--from", dest="from_file", help="读取对话的文件，省略则从 stdin")
    ing_p.add_argument("--model", default="claude-haiku-4-5",
                       help="auxiliary LLM 模型名")
    ing_p.add_argument("--dry-run", action="store_true",
                       help="不调 LLM，使用 stub extractor（用于测试）")
    ing_p.add_argument("--auto-accept", type=float, default=None,
                       help="confidence ≥ N 自动接受（默认全部 interactive）")
    ing_p.set_defaults(func=cmd_ingest)

    # export
    exp_p = sub.add_parser("export", help="把 brain 同步到某个 body")
    exp_p.add_argument("--target", required=True,
                       choices=["raw-prompt", "hermes"],
                       help="目标 body")
    exp_p.add_argument("--dry-run", action="store_true",
                       help="只打印会写什么，不实际写")
    exp_p.set_defaults(func=cmd_export)

    sub.add_parser("list-skills", help="列出所有可用 skill").set_defaults(func=cmd_list_skills)
    sub.add_parser("log-correction", help="交互式记一条 correction").set_defaults(func=cmd_log_correction)
    sub.add_parser("version", help="版本号").set_defaults(func=cmd_version)

    return p


def main(argv: list = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    # Backward-compat：第一个参数不是已知子命令时，当作 `run <args>`
    subcommands = {"run", "user", "memory", "ingest", "export",
                   "list-skills", "log-correction", "version"}
    help_flags = {"-h", "--help"}
    if not argv:
        argv = ["run"]
    elif argv[0] not in subcommands and argv[0] not in help_flags:
        argv = ["run"] + argv

    parser = build_parser()
    args = parser.parse_args(argv)

    if not hasattr(args, "func"):
        parser.print_help()
        return 0

    # run 缺 situation 时从 stdin 读
    if args.cmd == "run" and not getattr(args, "situation", None):
        try:
            args.situation = input("情境：").strip()
        except (KeyboardInterrupt, EOFError):
            return 1

    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
