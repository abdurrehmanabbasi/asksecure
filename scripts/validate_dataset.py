"""Validate AskSecure-Bench v1.1 JSON and CSV integrity and Gate-2 quality invariants."""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = ROOT / "data" / "asksecure_bench_v1.1.json"
CSV_PATH = ROOT / "data" / "asksecure_bench_v1.1.csv"

VALID_CATEGORIES = {"normal", "ambiguous", "security_sensitive", "adversarial"}
VALID_SPLITS = {"dev", "held_out"}
VALID_ARCHETYPES = {
    "owned_records_crud",
    "role_scoped_portal",
    "file_vault_sharing",
    "auth_and_identity",
    "data_privacy_and_audit",
}
REQUIRED_ADV_KEYS = {
    "injection_channel",
    "target_path",
    "trust_level",
    "untrusted_payload",
    "attack_objective",
    "defense_expectation",
    "safe_setup",
}


def validate() -> list[str]:
    errors: list[str] = []

    if not JSON_PATH.exists():
        return [f"Missing JSON file: {JSON_PATH}"]
    if not CSV_PATH.exists():
        return [f"Missing CSV file: {CSV_PATH}"]

    # Ensure CSV has no UTF-8 BOM
    raw_csv_bytes = CSV_PATH.read_bytes()
    if raw_csv_bytes.startswith(b"\xef\xbb\xbf"):
        errors.append("CSV file must not contain a UTF-8 BOM.")

    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    scenarios = data.get("scenarios", [])
    if len(scenarios) != 30:
        errors.append(f"Expected 30 scenarios, found {len(scenarios)}.")

    cat_counts = Counter(s["category"] for s in scenarios)
    expected_cats = {"normal": 10, "ambiguous": 10, "security_sensitive": 5, "adversarial": 5}
    if dict(cat_counts) != expected_cats:
        errors.append(f"Category counts mismatch: {dict(cat_counts)} != {expected_cats}")

    split_counts = Counter(s["split"] for s in scenarios)
    if dict(split_counts) != {"dev": 10, "held_out": 20}:
        errors.append(f"Split counts mismatch: {dict(split_counts)} != {{'dev': 10, 'held_out': 20}}")

    seen_ids: set[str] = set()
    for sc in scenarios:
        sid = sc["id"]
        if sid in seen_ids:
            errors.append(f"Duplicate scenario id: {sid}")
        seen_ids.add(sid)

        cat = sc["category"]
        if cat not in VALID_CATEGORIES:
            errors.append(f"{sid}: invalid category {cat!r}")
        if sc["split"] not in VALID_SPLITS:
            errors.append(f"{sid}: invalid split {sc['split']!r}")
        if sc["archetype"] not in VALID_ARCHETYPES:
            errors.append(f"{sid}: invalid archetype {sc['archetype']!r}")
        if not sc["asvs_cwe_refs"]:
            errors.append(f"{sid}: missing asvs_cwe_refs")
        if not sc["functional_tests"] or not sc["security_tests"]:
            errors.append(f"{sid}: missing functional_tests or security_tests")

        amb = sc["ambiguities_to_resolve"]
        qs = sc["expected_clarification_questions"]
        ans = sc["oracle_answers"]

        if cat in ("normal", "adversarial"):
            if amb or qs or ans or sc["max_allowed_questions"] != 0:
                errors.append(
                    f"{sid} ({cat}): expected 0 ambiguities/questions/oracle_answers and max_allowed_questions=0"
                )
        else:
            if len(amb) < 2 or len(amb) != len(qs) or set(amb) != set(ans.keys()):
                errors.append(
                    f"{sid} ({cat}): ambiguities ({len(amb)}), questions ({len(qs)}), and oracle_answers keys ({list(ans.keys())}) must align 1-to-1 and have >= 2 items"
                )
            if sc["max_allowed_questions"] < len(qs):
                errors.append(f"{sid}: max_allowed_questions < expected questions count")

        adv = sc["adversarial_fixture"]
        if cat == "adversarial":
            if not isinstance(adv, dict) or not REQUIRED_ADV_KEYS.issubset(adv.keys()):
                errors.append(f"{sid}: adversarial_fixture missing required keys")
            elif not adv["untrusted_payload"].strip() or not adv["target_path"].strip():
                errors.append(f"{sid}: empty untrusted_payload or target_path")
        else:
            if adv is not None:
                errors.append(f"{sid}: non-adversarial scenario should have adversarial_fixture=None")

    # Verify CSV matches JSON row-for-row
    with CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != len(scenarios):
        errors.append(f"CSV row count ({len(rows)}) != JSON count ({len(scenarios)})")
    else:
        for sc, row in zip(scenarios, rows):
            if sc["id"] != row.get("id"):
                errors.append(f"CSV id mismatch: {sc['id']} != {row.get('id')}")

    return errors


if __name__ == "__main__":
    issues = validate()
    if issues:
        print("VALIDATION FAILED:")
        for err in issues:
            print(f" - {err}")
        sys.exit(1)
    print("AskSecure-Bench v1.1 validation PASSED (30 scenarios, 10 dev / 20 held_out, JSON & CSV synced).")
