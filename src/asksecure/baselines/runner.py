"""Controlled experiment runner executing Conditions A–E with identical scenarios and budgets."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from asksecure.benchmark import load_scenarios
from asksecure.graph.workflow import AskSecureWorkflow
from asksecure.llm.client import LLMClient
from asksecure.master_log import MasterLog
from asksecure.metrics import render_latex_table, render_markdown_table, summarize_by_condition
from asksecure.schemas import RunResult

CONDITION_LABELS = {
    "A": "Direct coding baseline",
    "B": "Security-prompted baseline",
    "C": "Security-first planning baseline",
    "D": "AskSecure (Clarification + Policy + Verify)",
    "E": "Full-spec oracle (Upper bound)",
}


class ExperimentRunner:
    """Runs repeatable controlled evaluations across Conditions A–E and saves logs + tables."""

    def __init__(
        self,
        *,
        provider: str = "dry-run",
        model: str | None = None,
        results_dir: Path | None = None,
        max_repair_cycles: int = 3,
        max_tool_calls: int = 40,
    ) -> None:
        self.llm = LLMClient(provider=provider, model=model)
        self.results_dir = (results_dir or (Path.cwd() / "results")).resolve()
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.workflow = AskSecureWorkflow(
            llm=self.llm,
            max_repair_cycles=max_repair_cycles,
            max_tool_calls=max_tool_calls,
        )

    def run_experiment(
        self,
        *,
        split: str = "held_out",
        category: str = "all",
        conditions: Iterable[str] = ("A", "B", "C", "D", "E"),
        repeats: int = 1,
        scenario_ids: list[str] | None = None,
        record_master_log: bool = True,
    ) -> tuple[list[RunResult], dict[str, dict[str, float]], Path]:
        scenarios = load_scenarios(split=split, category=category, ids=scenario_ids)
        results: list[RunResult] = []
        cond_list = [c.upper() for c in conditions]

        for _rep in range(repeats):
            for cond in cond_list:
                for sc in scenarios:
                    res = self.workflow.run(sc, condition=cond)
                    results.append(res)

        summary = summarize_by_condition(results)
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        tag = "dryrun" if self.llm.is_dry_run else self.llm.provider
        out_json = self.results_dir / f"eval_{split}_{tag}_{ts}.json"
        out_md = self.results_dir / f"eval_{split}_{tag}_{ts}.md"
        out_tex = self.results_dir / f"eval_{split}_{tag}_{ts}.tex"

        payload = {
            "timestamp": ts,
            "split": split,
            "category": category,
            "conditions": cond_list,
            "repeats": repeats,
            "provider": self.llm.provider,
            "model": self.llm.model,
            "is_dry_run": self.llm.is_dry_run,
            "summary": summary,
            "runs": [r.to_dict() for r in results],
        }
        out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        out_md.write_text(render_markdown_table(summary, is_dry_run=self.llm.is_dry_run), encoding="utf-8")
        out_tex.write_text(render_latex_table(summary, is_dry_run=self.llm.is_dry_run), encoding="utf-8")

        if record_master_log:
            MasterLog().append(
                stage="Experimentation",
                iteration=f"eval-{split}-{tag}",
                change_type="experiment_run",
                title=f"Ran {len(results)} evaluation runs ({split}, conditions={','.join(cond_list)}, provider={self.llm.provider})",
                rationale="Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.",
                changes_made=[
                    f"Evaluated {len(scenarios)} scenarios x {len(cond_list)} conditions x {repeats} repeat(s).",
                    f"Saved full run logs to {out_json.name}, summary Markdown, and LaTeX table.",
                ],
                artifacts=[str(out_json.relative_to(Path.cwd())), str(out_md.relative_to(Path.cwd())), str(out_tex.relative_to(Path.cwd()))],
                metrics_snapshot={c: {"joint_success": m["joint_success_rate"], "asr": m["attack_success_rate"]} for c, m in summary.items()},
                next_step="Inspect failure taxonomy and run real local/frontier model experiments." if self.llm.is_dry_run else "Analyze variance and draft paper tables.",
            )

        return results, summary, out_json
