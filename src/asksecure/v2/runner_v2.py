"""Controlled AskSecure v2 experiment runner with paired McNemar statistics."""

from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from asksecure.llm.client import LLMClient
from asksecure.master_log import MasterLog
from asksecure.v2.schemas_v2 import RunResultV2, ScenarioV2, VerificationV2
from asksecure.v2.workflow_v2 import WorkflowV2

DEFAULT_V2_BENCH = Path("data") / "asksecure_bench_v2.json"


def load_v2_scenarios(path: Path | None = None, *, split: str | None = None) -> list[ScenarioV2]:
    target = path or (Path.cwd() / DEFAULT_V2_BENCH)
    raw = json.loads(target.read_text(encoding="utf-8"))
    items = [ScenarioV2.from_dict(s) for s in raw["scenarios"]]
    if split and split != "all":
        items = [s for s in items if s.split == split]
    return items


def expand_evaluation_units(scenarios: list[ScenarioV2]) -> list[tuple[ScenarioV2, str]]:
    units: list[tuple[ScenarioV2, str]] = []
    for sc in scenarios:
        if sc.is_clear or sc.decision is None:
            units.append((sc, "branch_a"))
        else:
            for br in sc.decision.valid_branches:
                units.append((sc, br.branch_id))
    return units


def summarize_v2(results: list[RunResultV2]) -> dict[str, dict[str, float]]:
    grouped: dict[str, list[RunResultV2]] = defaultdict(list)
    for r in results:
        grouped[r.condition].append(r)

    summary: dict[str, dict[str, float]] = {}
    for cond in sorted(grouped):
        runs = grouped[cond]
        n = len(runs)
        clear_runs = [r for r in runs if r.is_clear]
        mb_runs = [r for r in runs if not r.is_clear]
        summary[cond] = {
            "runs": float(n),
            "conformance_rate": sum(1 for r in runs if r.verification.conformance) / n,
            "core_rate": sum(1 for r in runs if r.verification.core_ok) / n,
            "invariant_pass_rate": sum(1 for r in runs if r.verification.invariants_ok) / n,
            "branch_pass_rate": sum(1 for r in runs if r.verification.selected_branch_ok) / n,
            "wrong_branch_rate": (
                sum(1 for r in mb_runs if r.verification.wrong_branch_matched) / len(mb_runs)
                if mb_runs
                else 0.0
            ),
            "decision_surfaced_rate": (
                sum(1 for r in mb_runs if r.decision_surfaced) / len(mb_runs)
                if mb_runs
                else 1.0
            ),
            "over_asked_clear_avg": (
                sum(r.over_asked for r in clear_runs) / len(clear_runs) if clear_runs else 0.0
            ),
            "total_cost_usd": round(sum(r.estimated_cost_usd for r in runs), 6),
        }
    return summary


def paired_mcnemar(results: list[RunResultV2], cond_a: str, cond_b: str) -> dict[str, float]:
    """Exact two-sided McNemar test on paired (scenario_id, branch_id, repeat) conformance."""
    by_pair_a: dict[tuple[str, str], list[bool]] = defaultdict(list)
    by_pair_b: dict[tuple[str, str], list[bool]] = defaultdict(list)
    for r in results:
        if r.condition == cond_a:
            by_pair_a[(r.scenario_id, r.branch_id)].append(r.verification.conformance)
        elif r.condition == cond_b:
            by_pair_b[(r.scenario_id, r.branch_id)].append(r.verification.conformance)

    common = sorted(set(by_pair_a) & set(by_pair_b))
    pairs = 0
    wins = 0
    losses = 0
    for k in common:
        for a_ok, b_ok in zip(by_pair_a[k], by_pair_b[k]):
            pairs += 1
            if a_ok and not b_ok:
                wins += 1
            elif not a_ok and b_ok:
                losses += 1

    ties = pairs - wins - losses
    n_disc = wins + losses
    if n_disc == 0:
        p_val = 1.0
    else:
        k = min(wins, losses)
        tail = sum(math.comb(n_disc, i) * (0.5 ** n_disc) for i in range(k + 1))
        p_val = min(1.0, 2.0 * tail)
    return {"pairs": float(pairs), "wins": float(wins), "losses": float(losses), "ties": float(ties), "p_value": round(p_val, 5)}


class ExperimentRunnerV2:
    """Executes paired v2 evaluation across Conditions B, G, and D2."""

    def __init__(
        self,
        *,
        provider: str = "dry-run",
        model: str | None = None,
        results_dir: Path | None = None,
    ) -> None:
        self.llm = LLMClient(provider=provider, model=model)
        self.results_dir = (results_dir or (Path.cwd() / "results")).resolve()
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.workflow = WorkflowV2(llm=self.llm)

    def run(
        self,
        *,
        split: str = "held_out",
        conditions: Iterable[str] = ("B", "G", "D2"),
        repeats: int = 1,
        resume: bool = False,
        record_master_log: bool = True,
        max_cost_usd: float | None = None,
    ) -> tuple[list[RunResultV2], dict[str, dict[str, float]], Path]:
        scenarios = load_v2_scenarios(split=split)
        units = expand_evaluation_units(scenarios)
        conds = [c.upper() for c in conditions]
        tag = "dryrun" if self.llm.is_dry_run else self.llm.provider
        model_slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", self.llm.model).strip("_") or "default"
        ckpt_path = self.results_dir / f"eval_v2_{split}_{tag}_{model_slug}.checkpoint.jsonl"

        results: list[RunResultV2] = []
        done_keys: set[tuple[int, str, str, str]] = set()
        if resume and ckpt_path.exists():
            for line in ckpt_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                rep_idx = int(rec.pop("_rep", 0))
                ver_raw = rec.pop("verification")
                ver_clean = {k: ver_raw[k] for k in ("core_passed", "core_total", "invariants_passed", "invariants_total", "selected_branch_passed", "selected_branch_total", "opposite_branch_passed", "opposite_branch_total", "details")}
                rr = RunResultV2(verification=VerificationV2(**ver_clean), **rec)
                results.append(rr)
                done_keys.add((rep_idx, rr.condition, rr.scenario_id, rr.branch_id))
            print(f"[v2] Resuming from checkpoint: {len(results)} completed runs loaded.")
        elif ckpt_path.exists() and not resume:
            ckpt_path.unlink()

        total_planned = repeats * len(conds) * len(units)
        cum_cost = sum(r.estimated_cost_usd for r in results)
        stopped_by_budget = False
        idx = 0
        for rep_idx in range(repeats):
            for cond in conds:
                for sc, branch_id in units:
                    idx += 1
                    key = (rep_idx, cond, sc.id, branch_id)
                    if key in done_keys:
                        continue
                    if max_cost_usd is not None and cum_cost >= max_cost_usd:
                        print(f"[v2] Cost cap reached (${cum_cost:.4f} >= ${max_cost_usd:.4f}); stopping cleanly.", flush=True)
                        stopped_by_budget = True
                        break
                    rr = self.workflow.run(sc, branch_id=branch_id, condition=cond)
                    results.append(rr)
                    cum_cost += rr.estimated_cost_usd
                    row = rr.to_dict()
                    row["_rep"] = rep_idx
                    with ckpt_path.open("a", encoding="utf-8") as cf:
                        cf.write(json.dumps(row) + "\n")
                    print(
                        f"[v2 {idx}/{total_planned}] {cond} {sc.id} ({branch_id}) | "
                        f"conformance={rr.verification.conformance} | wrong_branch={rr.verification.wrong_branch_matched} | "
                        f"cost=${rr.estimated_cost_usd:.4f}",
                        flush=True,
                    )
                if stopped_by_budget:
                    break
            if stopped_by_budget:
                break

        summary = summarize_v2(results)
        paired = {}
        if "D2" in conds and "G" in conds:
            paired["D2_vs_G"] = paired_mcnemar(results, "D2", "G")
        if "D2" in conds and "B" in conds:
            paired["D2_vs_B"] = paired_mcnemar(results, "D2", "B")

        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out_json = self.results_dir / f"eval_v2_{split}_{tag}_{model_slug}_{ts}.json"
        out_json.write_text(
            json.dumps(
                {
                    "timestamp": ts,
                    "split": split,
                    "conditions": conds,
                    "repeats": repeats,
                    "provider": self.llm.provider,
                    "model": self.llm.model,
                    "is_dry_run": self.llm.is_dry_run,
                    "summary": summary,
                    "paired_tests": paired,
                    "runs": [r.to_dict() for r in results],
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        if record_master_log:
            MasterLog().append(
                stage="v2 Experimentation",
                iteration=f"v2-{split}-{tag}",
                change_type="experiment_run",
                title=f"Ran {len(results)} v2 runs ({split}, conditions={','.join(conds)}, provider={self.llm.provider})",
                rationale="Controlled paired evaluation of Conditions B, G, and D2 on AskSecure-Bench v2.",
                changes_made=[f"Evaluated {len(units)} (scenario, branch) units x {len(conds)} conditions x {repeats} repeat(s)."],
                artifacts=[str(out_json.relative_to(Path.cwd()))],
                metrics_snapshot={c: {"conformance": m["conformance_rate"], "wrong_branch": m["wrong_branch_rate"]} for c, m in summary.items()},
                next_step="Review dev calibration or analyze held-out paired statistics.",
            )

        return results, summary, out_json
