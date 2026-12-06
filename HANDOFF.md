# AskSecure — Project Handoff & Continuation Guide

**Last Updated:** 2026-12-04

**Status:** Gates 0–2 and the frozen Tier 1 held-out sweep are complete. Prompts remain frozen. The fixed 19-paper research foundation is in `docs/RESEARCH_FOUNDATION_19.md`; no papers were added during that synthesis. The integrated proposal is in `docs/RESEARCH_PROPOSAL.md`, with the operational prospective protocol in `docs/PROTOCOL_V2.md`. Gate A’s accessible search is in `docs/LITERATURE_SEARCH_LOG.md`, while subscription-database coverage and full-text/citation review remain open. V1 remains exploratory; no paid runs are authorized.

---

## 1. Current Project State

### Completed Milestones
* **Project Milestone 1 — Research Plan & Positioning:**
  * Modular 6-WP plan, literature comparison matrix ([docs/RELATED_WORK.md](docs/RELATED_WORK.md)), and frozen experimental protocol ([docs/PROTOCOL.md](docs/PROTOCOL.md)).
* **Project Milestone 2 — `AskSecure-Bench v1.1` Dataset:**
  * Fixed all v1.0 issues and validated 30 scenarios (`10 dev` / `20 held_out`) across Normal (`N01`–`N10`), Ambiguous (`A01`–`A10`), Security-Sensitive (`S01`–`S05`), and Adversarial (`X01`–`X05`) categories.
  * Canonical files: `data/asksecure_bench_v1.1.json`, `data/asksecure_bench_v1.1.csv`, `scripts/validate_dataset.py` (original v1.0 archived in `data/AskSecure_Bench_v1.0.zip`).
* **Project Milestone 3 — Core Modular System, CLI & Exhibition GUI:**
  * **Policy Layer:** `src/asksecure/policy/guard.py` (workspace jail, command allowlist, budgets, env scrubbing, audit log, human-approval gate) & `untrusted.py`.
  * **LangGraph Workflow & Baselines (A–E):** `src/asksecure/graph/workflow.py` & `src/asksecure/baselines/runner.py`.
  * **Archetype Contracts & Live Demo:** `src/asksecure/archetypes/contracts.py`, `src/asksecure/preview_server.py`.
  * **CLI & Streamlit GUI:** `run_asksecure.py`, `src/asksecure/cli.py`, `app.py`.
  * **Master Iteration Log:** `logs/master_log.jsonl` & `docs/MASTER_LOG.md`.

In this handoff, “Project Milestones” describe research planning, dataset, and system delivery. `docs/PROTOCOL.md` uses “Operational Gates 0–2” for research freeze, verifier readiness, and development calibration; these two numbering schemes refer to different workstreams.
* **Step 1 — Python 3.12 Virtual Environment & Low-Cost APIs:**
  * `.venv` installed cleanly (`langgraph`, `fastapi`, `uvicorn`, `httpx`, `pytest`, `bandit`, `pip-audit`, `streamlit`, `rich`, `pandas`; `semgrep` scoped to non-Windows in `requirements.txt`).
  * `.env` configured locally with `OPENAI_API_KEY` (defaulting to ultra-low-cost `gpt-5-nano`; optional `OPENROUTER_API_KEY` for `openai/gpt-oss-20b` and `qwen/qwen-2.5-7b-instruct`).
* **Step 2 — Independent `HTTPX` Suites, Telemetry & `dev` Calibration:**
  * Added token + USD cost tracking (`schemas.py`, `llm/client.py`, `metrics.py`).
  * Added pre-written independent `FastAPI TestClient` (`HTTPX`) + `pytest` JUnit XML verification across all 5 archetypes (`src/asksecure/verifier/independent_tests.py`, `runner.py`).
  * Calibrated `gpt-5-nano` (`reasoning_effort="low"`, `$0.0013`–`$0.0062`/run) on `A01` and added FastAPI `Depends()` parameter-ordering guidance in `workflow.py`.

### Current Evidence and Blockers
* The benchmark validator passes: 30 scenarios, split into 10 `dev` and 20 `held_out` cases, with JSON and CSV synchronized.
* Last recorded local repository test run passed 22 tests before the latest clarification parser and verifier fixture compatibility edits; the edited source was syntax-checked afterward.
* Saved OpenAI development artifacts contain the historical dev runs; the completed empirical held-out run is `results/eval_held_out_openai_20261203T183747Z.json` (100 records, 20 scenarios × 5 conditions × 1 repeat, OpenAI `gpt-5-nano`). Its reproducible analysis is in the adjacent `_analysis.md` report and scenario-level `_scenario_breakdown.csv`.
* The A01/Condition D replacement canary (`results/eval_dev_openai_20261202T231413Z.json`) passed end-to-end at an estimated `$0.0045`.
* Gate 1 is implemented: the runner probes the exact Starlette/FastAPI `TestClient` path in a bounded child process before any paid run, and the independent verifier temporarily allows a 90-second behavioral-suite budget while preserving the normal 30-second policy command budget.
* External local validation completed the saved A01 suite in about 76 seconds and surfaced real generated-app failures (`submissions.created_at` missing and SQLite locking); it no longer reports a false 30-second infrastructure timeout. The managed sandbox still fails the loopback preflight, so live evaluation remains blocked there before any model request.
* The generation contract now explicitly requires `created_at TEXT NOT NULL`, UTC timestamps on inserts, SQLite timeouts, and cleanup/rollback on every request path. The saved A01 workspace is historical and still contains the pre-fix defects; new runs will receive the strengthened contract.
* Latest user-run 10-scenario D-only sweep (`results/eval_dev_openai_20261203T092908Z.json`) cost `$0.0248`: clarification recall `83.3%`, clarification complete `80%`, functional success `100%`, task and test security `100%`, verified success `100%`, end-to-end success `80%`, ASR `0%`, utility under attack `100%`, and zero violations. All scenarios passed functional and security tests. The two end-to-end misses were clarification-only: A01 recall `2/3` and S02 recall `2/4`. N02 now passes its corrected instructor-announcement tests; A04, A08, and S01 clarification recall is complete.
* N06 (`results/eval_dev_openai_20261202T235308Z.json`) passed functional and both security checks, but asked an unnecessary question; workflow now skips clarification model calls for scenarios with no ambiguities.
* The confirmation sweep validated the targeted app and verifier fixes. The protocol defines no numeric Gate 2 pass threshold, so the measured residual clarification misses were retained and prompts were frozen before Tier 1. Gate 2 is complete; do not revise prompts using held-out results.
* Recovery history: an initial held-out attempt disconnected after 86 runs, and one resume was blocked by local TestClient preflight. The later completed artifact contains 100 records and was independently reconciled against its stored verified, end-to-end, and ASR summaries. Recorded estimated cost is `$0.349367`; the earlier disconnected in-flight request may have incurred additional unrecorded provider cost.
* The previous handoff command incorrectly listed `X02` in the `dev` confirmation. `X02` is held out under the frozen protocol and must not be used for dev tuning.
* Interpretation guardrails: this is one repeat on one model. D and B each reached 14/20 verified runs; D reached 6/20 end-to-end versus B's 7/20; E reached 12/20 end-to-end with oracle answers. No attacks succeeded among the three held-out adversarial scenarios per condition. These are descriptive benchmark outcomes, not significance or general security claims.

---

## 2. How to Resume Immediately

Activate `.venv` in PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

### Run Verification & Demos
```powershell
# 1. Validate dataset & run fast unit tests
python scripts/validate_dataset.py
python -m pytest -v

# 2. Launch Streamlit Exhibition & Research GUI (PowerShell / Windows)
python -m streamlit run app.py

# 3. Launch browser-clickable IDOR vs. AskSecure comparison server
python run_asksecure.py serve-preview

# 4. View Master Research & Iteration Log
python run_asksecure.py log
```

### Continue Research (Next Steps)
- **Finish the 19-paper foundation:** Complete full-text extraction, methods/limitations comparisons, and citation verification within the fixed set documented in `docs/RESEARCH_FOUNDATION_19.md`. Do not expand the set without changing this scope explicitly.
- **Finish Gate A access checks:** Use institutional access to search ACM Digital Library, IEEE Xplore, and Scopus or Web of Science; update `docs/LITERATURE_SEARCH_LOG.md` with exact result counts and screen decisions. Only then close the novelty decision.
- **After Gate A:** If the gap survives, annotate a fresh v2 task set and validate branch-specific tests before considering model evaluation.
- **Protocol proposal:** `docs/PROTOCOL_V2.md` is a prospective draft. Its sample count, power analysis, D2 implementation, and cost cap still need to be finalized. It does not authorize paid evaluation.
- **Evidence boundary:** `results/eval_held_out_openai_20261203T183747Z_analysis.md` remains a one-repeat, one-model pilot. Do not tune prompts or code against its held-out scenarios, and do not reuse those inspected tasks as confirmatory v2 cases.
- **Do not rerun the old held-out sweep or start cross-model runs as the next step.** They would add cost without resolving the central novelty and measurement questions.
- **Exhibition & report:** `docs/PROJECT_REPORT.md` remains a report draft describing v1. Update research claims only after the audit and prospective study support them.
