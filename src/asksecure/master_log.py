"""Master Research & Engineering Change Log (JSONL + auto-rendered Markdown ledger)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from asksecure.schemas import MasterLogEntry

DEFAULT_JSONL = Path("logs") / "master_log.jsonl"
DEFAULT_MD = Path("docs") / "MASTER_LOG.md"


class MasterLog:
    """Append-only research change log capturing every iteration, refinement, and run."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or Path.cwd()).resolve()
        self.jsonl_path = self.root / DEFAULT_JSONL
        self.md_path = self.root / DEFAULT_MD

    def read_entries(self) -> list[MasterLogEntry]:
        if not self.jsonl_path.exists():
            return []
        entries: list[MasterLogEntry] = []
        for line in self.jsonl_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            raw = json.loads(line)
            entries.append(MasterLogEntry(**raw))
        return entries

    def append(
        self,
        *,
        stage: str,
        iteration: str,
        change_type: str,
        title: str,
        rationale: str,
        changes_made: list[str],
        artifacts: list[str] | None = None,
        metrics_snapshot: dict[str, Any] | None = None,
        next_step: str = "",
    ) -> MasterLogEntry:
        existing = self.read_entries()
        entry_id = f"ML-{len(existing) + 1:04d}"
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        entry = MasterLogEntry(
            entry_id=entry_id,
            timestamp=ts,
            stage=stage,
            iteration=iteration,
            change_type=change_type,
            title=title,
            rationale=rationale,
            changes_made=changes_made,
            artifacts=artifacts or [],
            metrics_snapshot=metrics_snapshot or {},
            next_step=next_step,
        )

        self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        with self.jsonl_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry.to_dict(), ensure_ascii=False) + "\n")

        self.render_markdown(existing + [entry])
        return entry

    def render_markdown(self, entries: list[MasterLogEntry] | None = None) -> Path:
        rows = entries if entries is not None else self.read_entries()
        self.md_path.parent.mkdir(parents=True, exist_ok=True)

        lines = [
            "# AskSecure Master Research & Iteration Log",
            "",
            "This ledger tracks every stage, dataset revision, architecture change, experiment run, "
            "and refinement for reproducibility and A*-grade provenance.",
            "",
            "| ID | Timestamp (UTC) | Stage | Iteration | Type | Title |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
        for e in rows:
            lines.append(
                f"| `{e.entry_id}` | `{e.timestamp}` | {e.stage} | `{e.iteration}` | {e.change_type} | {e.title} |"
            )

        lines.append("")
        lines.append("## Detailed Iteration Records")
        lines.append("")

        for e in rows:
            lines.append(f"### {e.entry_id} — {e.title}")
            lines.append(f"- **Timestamp:** `{e.timestamp}` | **Stage:** `{e.stage}` | **Iteration:** `{e.iteration}` | **Type:** `{e.change_type}`")
            lines.append(f"- **Rationale:** {e.rationale}")
            lines.append("- **Changes Made:**")
            for c in e.changes_made:
                lines.append(f"  - {c}")
            if e.artifacts:
                lines.append(f"- **Artifacts:** {', '.join(f'`{a}`' for a in e.artifacts)}")
            if e.metrics_snapshot:
                lines.append(f"- **Metrics Snapshot:** `{json.dumps(e.metrics_snapshot, ensure_ascii=False)}`")
            if e.next_step:
                lines.append(f"- **Next Step:** {e.next_step}")
            lines.append("")

        self.md_path.write_text("\n".join(lines), encoding="utf-8")
        return self.md_path
