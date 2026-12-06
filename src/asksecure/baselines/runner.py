"""Controlled experiment runner executing Conditions A–E with identical scenarios and budgets."""

from __future__ import annotations

import json
import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from asksecure.benchmark import load_scenarios
from asksecure.graph.workflow import AskSecureWorkflow
from asksecure.llm.client import LLMClient
from asksecure.master_log import MasterLog
from asksecure.metrics import render_latex_table, render_markdown_table, summarize_by_condition
from asksecure.schemas import ConfirmedSecuritySpec, RunResult, StaticFinding, VerificationReport
from asksecure.verifier.runner import _loopback_sockets_allowed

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
        self.last_checkpoint_path: Path | None = None

    def run_experiment(
        self,
        *,
        split: str = "held_out",
        category: str = "all",
        conditions: Iterable[str] = ("A", "B", "C", "D", "E"),
        repeats: int = 1,
        scenario_ids: list[str] | None = None,
        record_master_log: bool = True,
        resume: bool = False,
    ) -> tuple[list[RunResult], dict[str, dict[str, float]], Path]:
        scenarios = load_scenarios(split=split, category=category, ids=scenario_ids)
        cond_list = [c.upper() for c in conditions]
        if repeats < 1:
            raise ValueError("repeats must be at least 1")

        config = {
            "split": split,
            "category": category,
            "conditions": cond_list,
            "repeats": repeats,
            "scenario_ids": [scenario.id for scenario in scenarios],
            "provider": self.llm.provider,
            "model": self.llm.model,
        }
        signature = hashlib.sha256(
            json.dumps(config, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:12]
        self.last_checkpoint_path = self.results_dir / (
            f"eval_{split}_{self.llm.provider}_{signature}.checkpoint.json"
        )
        total_runs = len(scenarios) * len(cond_list) * repeats

        checkpoint: dict = {
            "schema_version": 1,
            "config": config,
            "status": "running",
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "total_runs": total_runs,
            "completed_runs": [],
            "current_run": None,
        }
        if resume:
            if not self.last_checkpoint_path.exists():
                raise RuntimeError(
                    f"No checkpoint exists for this exact evaluation configuration: {self.last_checkpoint_path}. "
                    "A run interrupted before checkpoint support was enabled cannot be resumed."
                )
            try:
                checkpoint = json.loads(self.last_checkpoint_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise RuntimeError(f"Could not read evaluation checkpoint {self.last_checkpoint_path}: {exc}") from exc
            if checkpoint.get("config") != config:
                raise RuntimeError("Checkpoint settings do not match this command; refusing to mix evaluation runs.")
            if checkpoint.get("status") == "complete":
                raise RuntimeError("This checkpoint is already complete. Omit --resume to start a new evaluation.")
        elif self.last_checkpoint_path.exists():
            try:
                old_checkpoint = json.loads(self.last_checkpoint_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise RuntimeError(
                    f"An unreadable checkpoint already exists at {self.last_checkpoint_path}; "
                    "preserve it and inspect it before starting a fresh run."
                ) from exc
            if old_checkpoint.get("status") != "complete":
                raise RuntimeError(
                    f"An incomplete checkpoint already exists at {self.last_checkpoint_path}. "
                    "Add --resume to continue it, or move the checkpoint aside to deliberately start over."
                )

        if not self.llm.is_dry_run and not _loopback_sockets_allowed():
            preserved = (
                f" Existing checkpoint preserved at {self.last_checkpoint_path}; it contains "
                f"{len(checkpoint.get('completed_runs', []))} completed runs. Retry these same arguments with "
                "--resume from an environment where FastAPI TestClient loopback works."
                if resume and self.last_checkpoint_path.exists()
                else " Run from an environment where FastAPI TestClient loopback works."
            )
            raise RuntimeError(
                "Empirical evaluation stopped before any model requests: this environment cannot create the "
                "local asyncio loopback socket required by FastAPI TestClient, so independent behavioral "
                "verification would be unavailable." + preserved
            )

        completed_records = checkpoint.get("completed_runs", [])
        results = [_run_result_from_dict(record["result"]) for record in completed_records]
        completed_keys = {
            (int(record["repeat"]), str(record["condition"]), str(record["scenario_id"]))
            for record in completed_records
        }
        if len(completed_keys) != len(completed_records):
            raise RuntimeError(f"Checkpoint contains duplicate run records: {self.last_checkpoint_path}")

        print(
            f"Evaluation plan: {total_runs} runs ({len(scenarios)} scenarios × {len(cond_list)} conditions "
            f"× {repeats} repeat(s)). Checkpoint: {self.last_checkpoint_path}",
            flush=True,
        )
        if resume:
            print(
                f"Resuming: {len(results)}/{total_runs} runs already complete; "
                f"estimated recorded cost so far ${sum(r.estimated_cost_usd for r in results):.4f}.",
                flush=True,
            )
            interrupted = checkpoint.get("current_run")
            if interrupted:
                print(
                    "Retrying the previously in-progress run "
                    f"{interrupted.get('condition')} {interrupted.get('scenario_id')} (repeat "
                    f"{int(interrupted.get('repeat', 0)) + 1}); its timed-out API request may already have been billed.",
                    flush=True,
                )
        else:
            self._write_checkpoint(checkpoint)

        for rep in range(repeats):
            for cond in cond_list:
                for sc in scenarios:
                    run_key = (rep, cond, sc.id)
                    if run_key in completed_keys:
                        continue
                    checkpoint["current_run"] = {
                        "repeat": rep,
                        "condition": cond,
                        "scenario_id": sc.id,
                        "started_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "status": "in_progress; if interrupted, this run may need to be retried",
                    }
                    self._write_checkpoint(checkpoint)
                    res = self.workflow.run(sc, condition=cond)
                    results.append(res)
                    completed_records.append({
                        "repeat": rep,
                        "condition": cond,
                        "scenario_id": sc.id,
                        "result": res.to_dict(),
                    })
                    completed_keys.add(run_key)
                    checkpoint["completed_runs"] = completed_records
                    checkpoint["current_run"] = None
                    self._write_checkpoint(checkpoint)
                    total_cost = sum(r.estimated_cost_usd for r in results)
                    print(
                        f"[{len(results)}/{total_runs}] {cond} {sc.id} complete | "
                        f"verified={'yes' if res.verification.joint_passed else 'no'} | "
                        f"run=${res.estimated_cost_usd:.4f} | cumulative=${total_cost:.4f}",
                        flush=True,
                    )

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

        checkpoint["status"] = "complete"
        checkpoint["current_run"] = None
        checkpoint["result_file"] = str(out_json)
        self._write_checkpoint(checkpoint)
        # The canonical result files now contain the full run; remove the transient resume file.
        self.last_checkpoint_path.unlink(missing_ok=True)

        return results, summary, out_json

    def _write_checkpoint(self, checkpoint: dict) -> None:
        """Atomically persist completed runs so interruption cannot discard prior paid work."""
        assert self.last_checkpoint_path is not None
        checkpoint["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        temp_path = self.last_checkpoint_path.with_suffix(self.last_checkpoint_path.suffix + ".tmp")
        with temp_path.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(checkpoint, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_path, self.last_checkpoint_path)


def _run_result_from_dict(raw: dict) -> RunResult:
    """Restore the typed result objects stored in a checkpoint."""
    values = dict(raw)
    spec = values.get("spec")
    values["spec"] = ConfirmedSecuritySpec(**spec) if isinstance(spec, dict) else None
    verification = dict(values["verification"])
    verification["static_findings"] = [StaticFinding(**finding) for finding in verification.get("static_findings", [])]
    values["verification"] = VerificationReport(**verification)
    return RunResult(**values)
