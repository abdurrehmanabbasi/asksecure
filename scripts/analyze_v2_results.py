"""Create a reproducible, offline statistical analysis of AskSecure v2 held-out JSONs."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

DEFAULT_INPUTS = [
    Path("results/eval_v2_held_out_openai_gpt-4.1-mini_20261226T222017Z.json"),
    Path("results/eval_v2_held_out_openai_gpt-5.4-mini_20261226T212919Z.json"),
]
CONDITIONS = ("B", "G", "D2")
ARCHETYPES = ("team_visibility", "collaboration_scope", "lifecycle_deadline", "approval_delegation")


def is_conformance(run: dict[str, Any]) -> bool:
    v = run["verification"]
    return (
        v.get("core_total", 0) > 0
        and v.get("core_passed", 0) == v.get("core_total", -1)
        and v.get("invariants_total", 0) > 0
        and v.get("invariants_passed", 0) == v.get("invariants_total", -1)
        and v.get("selected_branch_total", 0) > 0
        and v.get("selected_branch_passed", 0) == v.get("selected_branch_total", -1)
        and v.get("opposite_branch_passed", 0) == 0
    )


def is_core_ok(run: dict[str, Any]) -> bool:
    v = run["verification"]
    return v.get("core_total", 0) > 0 and v.get("core_passed", 0) == v.get("core_total", -1)


def is_inv_ok(run: dict[str, Any]) -> bool:
    v = run["verification"]
    return v.get("invariants_total", 0) > 0 and v.get("invariants_passed", 0) == v.get("invariants_total", -1)


def is_branch_ok(run: dict[str, Any]) -> bool:
    v = run["verification"]
    return (
        v.get("selected_branch_total", 0) > 0
        and v.get("selected_branch_passed", 0) == v.get("selected_branch_total", -1)
    )


def is_wrong_branch(run: dict[str, Any]) -> bool:
    if run.get("is_clear"):
        return False
    v = run["verification"]
    return v.get("opposite_branch_passed", 0) > 0 and not is_branch_ok(run)


def wilson_ci(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def fmt_rate_ci(k: int, n: int) -> str:
    if n == 0:
        return "n/a"
    lo, hi = wilson_ci(k, n)
    return f"{k}/{n} ({k / n:.1%}; 95% CI {lo:.1%}–{hi:.1%})"


def exact_mcnemar(pairs: list[tuple[bool, bool]]) -> dict[str, Any]:
    wins = sum(1 for a, b in pairs if a and not b)
    losses = sum(1 for a, b in pairs if not a and b)
    ties = len(pairs) - wins - losses
    n_disc = wins + losses
    if n_disc == 0:
        p_val = 1.0
    else:
        k = min(wins, losses)
        tail = sum(math.comb(n_disc, i) * (0.5 ** n_disc) for i in range(k + 1))
        p_val = min(1.0, 2.0 * tail)
    return {
        "pairs": len(pairs),
        "wins": wins,
        "losses": losses,
        "ties": ties,
        "p_value": p_val,
    }


def summarize_model(runs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for cond in CONDITIONS:
        grp = [r for r in runs if r["condition"] == cond]
        mb = [r for r in grp if not r["is_clear"]]
        clr = [r for r in grp if r["is_clear"]]
        n = len(grp)
        out[cond] = {
            "n": n,
            "conformance": sum(is_conformance(r) for r in grp),
            "core": sum(is_core_ok(r) for r in grp),
            "invariants": sum(is_inv_ok(r) for r in grp),
            "branch": sum(is_branch_ok(r) for r in grp),
            "wrong_branch": sum(is_wrong_branch(r) for r in mb),
            "mb_n": len(mb),
            "surfaced": sum(bool(r.get("decision_surfaced")) for r in mb),
            "over_asked_avg": sum(r.get("over_asked", 0) for r in clr) / len(clr) if clr else 0.0,
            "avg_repairs": sum(r.get("repair_cycles_used", 0) for r in grp) / n if n else 0.0,
            "cost": sum(r.get("estimated_cost_usd", 0.0) for r in grp),
            "tokens": sum(r.get("prompt_tokens", 0) + r.get("completion_tokens", 0) for r in grp),
        }
    return out


def analyze(paths: list[Path], out_md: Path, out_csv: Path) -> None:
    datasets = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
    lines: list[str] = [
        "# AskSecure v2 Held-Out Statistical Analysis",
        "",
        f"Generated from {len(datasets)} held-out evaluation artifact(s) across {sum(len(d['runs']) for d in datasets)} total runs.",
        "",
    ]

    pooled_runs: list[tuple[str, dict[str, Any]]] = []
    csv_rows: list[dict[str, Any]] = []

    for d in datasets:
        model = d["model"]
        runs = d["runs"]
        total_cost = sum(r.get("estimated_cost_usd", 0.0) for r in runs)
        summary = summarize_model(runs)

        lines.extend([
            f"## Model: `{model}` (`{len(runs)}` runs, `${total_cost:.4f}` total)",
            "",
            "| Cond | Conformance (95% CI) | Core | Invariants | Selected Branch | Wrong-Branch (MB) | Surfaced (MB) | Over-Asked | Avg Repairs | Cost (USD) |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ])
        for cond in CONDITIONS:
            s = summary[cond]
            n = s["n"]
            mb_n = s["mb_n"]
            lines.append(
                f"| **{cond}** | {fmt_rate_ci(s['conformance'], n)} | "
                f"{s['core']}/{n} ({s['core']/n:.1%}) | "
                f"{s['invariants']}/{n} ({s['invariants']/n:.1%}) | "
                f"{s['branch']}/{n} ({s['branch']/n:.1%}) | "
                f"{s['wrong_branch']}/{mb_n} ({s['wrong_branch']/mb_n:.1%}) | "
                f"{s['surfaced']}/{mb_n} ({s['surfaced']/mb_n:.1%}) | "
                f"{s['over_asked_avg']:.2f} | {s['avg_repairs']:.2f} | ${s['cost']:.4f} |"
            )

        by_c = {c: {(r["scenario_id"], r["branch_id"]): r for r in runs if r["condition"] == c} for c in CONDITIONS}
        keys = sorted(by_c["D2"].keys())
        mb_keys = [k for k in keys if not by_c["D2"][k]["is_clear"]]

        lines.extend([
            "",
            f"### Paired Exact McNemar Tests (`{model}`)",
            "",
            "| Contrast | Metric | Pairs | Wins | Losses | Ties | Exact *p*-value |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | ---: |",
        ])
        for cmp_cond in ("B", "G"):
            for m_label, m_keys, fn in [
                ("Conformance", keys, is_conformance),
                ("Selected-Branch Pass", keys, is_branch_ok),
                ("No Wrong-Branch (MB)", mb_keys, lambda r: not is_wrong_branch(r)),
            ]:
                mc = exact_mcnemar([(fn(by_c["D2"][k]), fn(by_c[cmp_cond][k])) for k in m_keys])
                lines.append(
                    f"| **D2 vs {cmp_cond}** | {m_label} | {mc['pairs']} | {mc['wins']} | {mc['losses']} | {mc['ties']} | {mc['p_value']:.5f} |"
                )

        lines.extend([
            "",
            f"### Conformance by Archetype (`{model}`)",
            "",
            "| Archetype | B | G | D2 |",
            "| :--- | ---: | ---: | ---: |",
        ])
        for arch in ARCHETYPES:
            cells = []
            for cond in CONDITIONS:
                sub = [r for r in runs if r["condition"] == cond and r["archetype"] == arch]
                ok = sum(is_conformance(r) for r in sub)
                cells.append(f"{ok}/{len(sub)} ({ok/len(sub):.1%})")
            lines.append(f"| `{arch}` | {cells[0]} | {cells[1]} | {cells[2]} |")
        lines.append("")

        for r in runs:
            pooled_runs.append((model, r))
            csv_rows.append({
                "model": model,
                "scenario_id": r["scenario_id"],
                "branch_id": r["branch_id"],
                "archetype": r["archetype"],
                "is_clear": r["is_clear"],
                "condition": r["condition"],
                "conformance": int(is_conformance(r)),
                "core_ok": int(is_core_ok(r)),
                "invariants_ok": int(is_inv_ok(r)),
                "branch_ok": int(is_branch_ok(r)),
                "wrong_branch": int(is_wrong_branch(r)),
                "decision_surfaced": int(bool(r.get("decision_surfaced"))),
                "over_asked": r.get("over_asked", 0),
                "repair_cycles_used": r.get("repair_cycles_used", 0),
                "estimated_cost_usd": r.get("estimated_cost_usd", 0.0),
            })

    if len(datasets) > 1:
        by_mc = {c: {(m, r["scenario_id"], r["branch_id"]): r for m, r in pooled_runs if r["condition"] == c} for c in CONDITIONS}
        pkeys = sorted(by_mc["D2"].keys())
        pmb_keys = [k for k in pkeys if not by_mc["D2"][k]["is_clear"]]
        lines.extend([
            f"## Pooled Paired Exact McNemar Tests (`{len(datasets)}` models, `N = {len(pkeys)}` pairs)",
            "",
            "| Contrast | Metric | Pairs | Wins | Losses | Ties | Exact *p*-value |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | ---: |",
        ])
        for cmp_cond in ("B", "G"):
            for m_label, m_keys, fn in [
                ("Conformance", pkeys, is_conformance),
                ("Selected-Branch Pass", pkeys, is_branch_ok),
                ("No Wrong-Branch (MB)", pmb_keys, lambda r: not is_wrong_branch(r)),
            ]:
                mc = exact_mcnemar([(fn(by_mc["D2"][k]), fn(by_mc[cmp_cond][k])) for k in m_keys])
                lines.append(
                    f"| **D2 vs {cmp_cond}** | {m_label} | {mc['pairs']} | {mc['wins']} | {mc['losses']} | {mc['ties']} | {mc['p_value']:.5f} |"
                )
        lines.append("")

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines), encoding="utf-8")

    with out_csv.open("w", newline="", encoding="utf-8") as cf:
        writer = csv.DictWriter(cf, fieldnames=list(csv_rows[0].keys()))
        writer.writeheader()
        writer.writerows(csv_rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze AskSecure v2 held-out JSON results")
    parser.add_argument("--inputs", nargs="+", type=Path, default=DEFAULT_INPUTS)
    parser.add_argument("--out-md", type=Path, default=Path("results/v2_held_out_analysis.md"))
    parser.add_argument("--out-csv", type=Path, default=Path("results/v2_held_out_breakdown.csv"))
    args = parser.parse_args()
    analyze(args.inputs, args.out_md, args.out_csv)
    print(f"Wrote {args.out_md} and {args.out_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
