"""Hermes adapter — 把 brain 数据写到 ~/.hermes/memories/。

让 Hermes 直接消费 your-brain 的内容。Hermes 启动会读 ~/.hermes/memories/{SOUL,USER,MEMORY}.md。

设计：
- 单向写 —— 永远不从 Hermes 读回，避免任何 lock-in
- 把 your-brain 的 USER.md / MEMORY.md（entry-based，§ 分隔）拼成 Hermes 兼容格式
  Hermes 也用 § 分隔，所以基本可直接传
- preferences.yaml 的 hard_rules / red_lines 追加到 SOUL.md 末尾
  （Hermes 没有对应概念，但 SOUL.md 会被注入到 system prompt，规则进 SOUL 同样有效）
- 写之前永远备份 Hermes 原有的文件到 .your-brain-backup.<ts>.bak
"""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import List

import yaml

from brain.adapters.base import Adapter, ExportResult
from brain.atomic import atomic_write
from brain.snapshot import Snapshot
from brain.store import ENTRY_DELIMITER


class HermesAdapter(Adapter):
    name = "hermes"

    def __init__(self, hermes_home: Path = None):
        self.hermes_home = Path(hermes_home) if hermes_home else Path.home() / ".hermes"
        self.memories_dir = self.hermes_home / "memories"

    # -- 内部组装 ------------------------------------------------------------

    def _compose_soul(self, snap: Snapshot) -> str:
        """SOUL.md = brain.soul + 把 hard_rules/red_lines/defaults 追加上去。"""
        parts: List[str] = []
        if snap.soul.strip():
            parts.append(snap.soul.strip())

        if snap.hard_rules:
            body = yaml.dump(snap.hard_rules, allow_unicode=True, sort_keys=False).strip()
            parts.append(f"## Hard Rules（绝对不能违反）\n{body}")
        if snap.red_lines:
            body = yaml.dump(snap.red_lines, allow_unicode=True, sort_keys=False).strip()
            parts.append(f"## Red Lines（触碰即停止）\n{body}")
        if snap.defaults:
            body = yaml.dump(snap.defaults, allow_unicode=True, sort_keys=False).strip()
            parts.append(f"## Defaults\n{body}")

        return "\n\n".join(parts) + "\n"

    def _compose_entries(self, entries: tuple) -> str:
        """entries → § 分隔的 Hermes 兼容格式。"""
        if not entries:
            return ""
        return ENTRY_DELIMITER.join(e.strip() for e in entries if e.strip()) + "\n"

    # -- 备份 ----------------------------------------------------------------

    def _backup_if_exists(self, path: Path, ts: str) -> Path:
        """如果 path 存在，备份到 .your-brain-backup.<ts>.bak"""
        if not path.exists():
            return None
        backup = path.with_suffix(path.suffix + f".your-brain-backup.{ts}.bak")
        shutil.copy2(path, backup)
        return backup

    # -- export 主入口 ------------------------------------------------------

    def export(self, snapshot: Snapshot, *, dry_run: bool = False) -> ExportResult:
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        files_written: List[str] = []
        backups: List[str] = []

        soul_content = self._compose_soul(snapshot)
        user_content = self._compose_entries(snapshot.user_entries)
        memory_content = self._compose_entries(snapshot.memory_entries)

        targets = [
            (self.memories_dir / "SOUL.md", soul_content),
            (self.memories_dir / "USER.md", user_content),
            (self.memories_dir / "MEMORY.md", memory_content),
        ]

        if not dry_run:
            self.memories_dir.mkdir(parents=True, exist_ok=True)

        for path, content in targets:
            if not content.strip():
                continue
            if not dry_run:
                bkp = self._backup_if_exists(path, ts)
                if bkp is not None:
                    backups.append(str(bkp))
                atomic_write(path, content)
            files_written.append(str(path))

        summary_parts = [f"{len(files_written)} files"]
        if backups:
            summary_parts.append(f"{len(backups)} backups")
        return ExportResult(
            target=self.name,
            files_written=files_written + [f"(backup: {b})" for b in backups],
            summary=", ".join(summary_parts),
            dry_run=dry_run,
        )


__all__ = ["HermesAdapter"]
