# AskSecure — Project Handoff & Continuation Guide

**Last Updated:** 2026-12-03  
**Status:** Step 2 Complete (Ready for `dev` confirmation & Step 3 `held_out` empirical evaluation)

---

## 1. Current Project State

### Completed Milestones
* **Gate 1 — Research Plan & Positioning:**
  * Modular 6-WP plan, literature comparison matrix ([docs/RELATED_WORK.md](docs/RELATED_WORK.md)), and frozen experimental protocol ([docs/PROTOCOL.md](docs/PROTOCOL.md)).
* **Gate 2 — `AskSecure-Bench v1.1` Dataset:**
  * Fixed all v1.0 issues and validated 30 scenarios (`10 dev` / `20 held_out`) across Normal (`N01`–`N10`), Ambiguous (`A01`–`A10`), Security-Sensitive (`S01`–`S05`), and Adversarial (`X01`–`X05`) categories.
  * Canonical files: `data/asksecure_bench_v1.1.json`, `data/asksecure_bench_v1.1.csv`, `scripts/validate_dataset.py` (original v1.0 archived in `data/AskSecure_Bench_v1.0.zip`).
* **Gate 3 — Core Modular System, CLI & Exhibition GUI:**
  * **Policy Layer:** `src/asksecure/policy/guard.py` (workspace jail, command allowlist, budgets, env scrubbing, audit log, human-approval gate) & `untrusted.py`.
  * **LangGraph Workflow & Baselines (A–E):** `src/asksecure/graph/workflow.py` & `src/asksecure/baselines/runner.py`.
  * **Archetype Contracts & Live Demo:** `src/asksecure/archetypes/contracts.py`, `src/asksecure/preview_server.py`.
  * **CLI & Streamlit GUI:** `run_asksecure.py`, `src/asksecure/cli.py`, `app.py`.
  * **Master Iteration Log:** `logs/master_log.jsonl` & `docs/MASTER_LOG.md`.
* **Step 1 — Python 3.12 Virtual Environment & Low-Cost APIs:**
  * `.venv` installed cleanly (`langgraph`, `fastapi`, `uvicorn`, `httpx`, `pytest`, `bandit`, `pip-audit`, `streamlit`, `rich`, `pandas`; `semgrep` scoped to non-Windows in `requirements.txt`).
  * `.env` configured locally with `OPENAI_API_KEY` (defaulting to ultra-low-cost `gpt-5-nano`; optional `OPENROUTER_API_KEY` for `openai/gpt-oss-20b` and `qwen/qwen-2.5-7b-instruct`).
* **Step 2 — Independent `HTTPX` Suites, Telemetry & `dev` Calibration:**
  * Added token + USD cost tracking (`schemas.py`, `llm/client.py`, `metrics.py`).
  * Added pre-written independent `FastAPI TestClient` (`HTTPX`) + `pytest` JUnit XML verification across all 5 archetypes (`src/asksecure/verifier/independent_tests.py`, `runner.py`).
  * Calibrated `gpt-5-nano` (`reasoning_effort="low"`, `$0.0013`–`$0.0062`/run) on `A01` and added FastAPI `Depends()` parameter-ordering guidance in `workflow.py`.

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

# 2. Launch Streamlit Exhibition & Research GUI
streamlit run app.py

# 3. Launch browser-clickable IDOR vs. AskSecure comparison server
python run_asksecure.py serve-preview

# 4. View Master Research & Iteration Log
python run_asksecure.py log
```

### Continue Research Experiments (Next Steps)
1. **Confirm Step 2 `dev` fix (`N01`, `A01`, `X02`):**
   ```powershell
   python run_asksecure.py eval --split dev --ids N01,A01,X02 --conditions A,D --provider openai --model gpt-5-nano
   ```
2. **Run Step 3 — Frozen `held_out` Empirical Sweep (20 scenarios × Conditions A–E):**
   ```powershell
   python run_asksecure.py eval --split held_out --conditions A,B,C,D,E --repeats 1 --provider openai --model gpt-5-nano
   ```
3. **Cross-Model Open-Weight Comparison (after adding `OPENROUTER_API_KEY` to `.env`):**
   ```powershell
   python run_asksecure.py eval --split held_out --conditions A,B,C,D,E --repeats 1 --provider openrouter --model openai/gpt-oss-20b
   python run_asksecure.py eval --split held_out --conditions A,B,C,D,E --repeats 1 --provider openrouter --model qwen/qwen-2.5-7b-instruct
   ```
4. **Step 4 — Exhibition & Paper Draft:**
   * Record backup demo video of `streamlit run app.py` + `serve-preview`.
   * Compile the A\* paper using `docs/RELATED_WORK.md`, `docs/PROTOCOL.md`, `docs/MASTER_LOG.md`, and generated `results/*.tex` tables.
