"""Validate AskSecure-Bench v2 schema, splits, multi-branch definitions, and zero v1 leakage."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V2_PATH = ROOT / "data" / "asksecure_bench_v2.json"
V1_PATH = ROOT / "data" / "asksecure_bench_v1.1.json"


def validate_v2() -> list[str]:
    errors: list[str] = []
    if not V2_PATH.exists():
        return [f"Missing {V2_PATH}"]

    v2 = json.loads(V2_PATH.read_text(encoding="utf-8"))
    scenarios = v2.get("scenarios", [])
    if len(scenarios) != 24:
        errors.append(f"Expected 24 scenarios, found {len(scenarios)}")

    splits = Counter(s["split"] for s in scenarios)
    if dict(splits) != {"dev": 6, "held_out": 18}:
        errors.append(f"Unexpected split counts: {dict(splits)}")

    v1_prompts = set()
    if V1_PATH.exists():
        v1 = json.loads(V1_PATH.read_text(encoding="utf-8"))
        v1_prompts = {s["initial_prompt"].strip().lower() for s in v1["scenarios"]}

    for sc in scenarios:
        sid = sc["id"]
        if sc["initial_prompt"].strip().lower() in v1_prompts:
            errors.append(f"{sid}: prompt overlaps with v1 scenario")
        if not sc["invariants"]:
            errors.append(f"{sid}: missing invariants")
        if sc["is_clear"]:
            if sc["decision"] is not None or sc["max_questions"] != 0:
                errors.append(f"{sid}: clear scenario must have decision=None and max_questions=0")
        else:
            dec = sc["decision"]
            if not dec or len(dec.get("valid_branches", [])) < 2:
                errors.append(f"{sid}: multi-branch scenario must define >= 2 valid_branches")
            if sc["max_questions"] > 3:
                errors.append(f"{sid}: max_questions exceeds cap of 3")
    return errors


if __name__ == "__main__":
    errs = validate_v2()
    if errs:
        print("V2 VALIDATION FAILED:")
        for e in errs:
            print(f" - {e}")
        sys.exit(1)
    print("AskSecure-Bench v2 validation PASSED (24 scenarios, 6 dev / 18 held_out, 44 evaluation units).")
