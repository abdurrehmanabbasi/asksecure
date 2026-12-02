# AskSecure Master Research & Iteration Log

This ledger tracks every stage, dataset revision, architecture change, experiment run, and refinement for reproducibility and A*-grade provenance.

| ID | Timestamp (UTC) | Stage | Iteration | Type | Title |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ML-0001` | `2026-12-02T11:39:08Z` | Gate 1: Research Positioning | `v0.1-plan` | architecture | Established modular Stage-Gate project plan and A* experimental protocol |
| `ML-0002` | `2026-12-02T11:39:08Z` | Gate 2: Dataset Audit | `v1.1-bench` | dataset_update | Audited AskSecure-Bench v1.0 and upgraded to validated v1.1 |
| `ML-0003` | `2026-12-02T11:39:08Z` | Gate 3: System Implementation | `v0.1-core` | architecture | Implemented PolicyGuard, LangGraph workflow, Verifier, CLI, and Streamlit GUI |
| `ML-0004` | `2026-12-02T11:39:36Z` | Experimentation | `eval-held_out-dryrun` | experiment_run | Ran 100 evaluation runs (held_out, conditions=A,B,C,D,E, provider=dry-run) |
| `ML-0005` | `2026-12-02T19:18:51Z` | Refinement | `v0.2-api` | architecture | Switched primary LLM backend to OpenAI (gpt-5-nano) and OpenRouter (gpt-oss-20b / qwen-2.5-7b-instruct) |
| `ML-0006` | `2026-12-02T20:04:03Z` | Step 1: Environment Setup | `v0.2-env` | bugfix | Fixed Windows semgrep wheel backtrack in requirements.txt and verified full .venv install |
| `ML-0007` | `2026-12-02T20:28:27Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 2 evaluation runs (dev, conditions=A,D, provider=openai) |
| `ML-0008` | `2026-12-02T20:49:56Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 2 evaluation runs (dev, conditions=A,D, provider=openai) |
| `ML-0009` | `2026-12-02T20:50:33Z` | Step 2: Dev Calibration & Verifiers | `v0.3-step2` | refinement | Implemented independent HTTPX/pytest suites, token/cost telemetry, and live gpt-5-nano dev calibration |
| `ML-0010` | `2026-12-02T20:53:56Z` | Checkpoint: Project Handoff | `v0.3-handoff` | documentation | Saved project state, HANDOFF.md, and git checkpoint for seamless continuation |

## Detailed Iteration Records

### ML-0001 — Established modular Stage-Gate project plan and A* experimental protocol
- **Timestamp:** `2026-12-02T11:39:08Z` | **Stage:** `Gate 1: Research Positioning` | **Iteration:** `v0.1-plan` | **Type:** `architecture`
- **Rationale:** Combine security-critical ambiguity clarification with deterministic policy controls, OWASP ASVS 5.0.0 mapping, and 5-condition comparative evaluation.
- **Changes Made:**
  - Defined 6 modular Work Packages (WP1-WP6) and 6 Stage-Gates.
  - Anchored Related Work against ClarifyGPT, ClarifyCodeBench, AgentDojo, SWE-agent, SecRepoBench, SECODEPLT, BaxBench, MCP-Secure, and SecureFlow.
  - Added Condition E (Full-Spec Oracle) and fixed task/test denominators to eliminate baseline information bias.
- **Artifacts:** `docs/RELATED_WORK.md`, `docs/PROTOCOL.md`
- **Next Step:** Audit AskSecure-Bench v1.0 seed dataset (Gate 2).

### ML-0002 — Audited AskSecure-Bench v1.0 and upgraded to validated v1.1
- **Timestamp:** `2026-12-02T11:39:08Z` | **Stage:** `Gate 2: Dataset Audit` | **Iteration:** `v1.1-bench` | **Type:** `dataset_update`
- **Rationale:** Seed v1.0 had inverted adversarial fixtures, collapsed ambiguity strings, missing dev/held_out split, and CSV UTF-8 BOM.
- **Changes Made:**
  - Fixed X01-X05: cleared ambiguity lists, moved actual malicious text to untrusted_payload with injection_channel and target_path.
  - Split A01-A10 and S01-S05 into atomic ambiguity keys, 1-to-1 clarification questions, and keyed oracle_answers.
  - Added strict 10 dev / 20 held_out split, multi-label tags, 5 archetype contracts, OWASP ASVS/CWE tags, and prototype_boundary specs.
  - Added automated Gate-2 validator scripts/validate_dataset.py.
- **Artifacts:** `data/asksecure_bench_v1.1.json`, `data/asksecure_bench_v1.1.csv`, `scripts/validate_dataset.py`
- **Metrics Snapshot:** `{"total_scenarios": 30, "dev_split": 10, "held_out_split": 20}`
- **Next Step:** Build deterministic Policy Layer, LangGraph workflow, CLI, and Streamlit GUI (Gate 3).

### ML-0003 — Implemented PolicyGuard, LangGraph workflow, Verifier, CLI, and Streamlit GUI
- **Timestamp:** `2026-12-02T11:39:08Z` | **Stage:** `Gate 3: System Implementation` | **Iteration:** `v0.1-core` | **Type:** `architecture`
- **Rationale:** Deliver a reproducible research platform and high-impact live exhibition showcase.
- **Changes Made:**
  - Implemented pure-Python PolicyGuard (path jail, command allowlist, tool budgets, env scrubbing, audit JSONL, human approval gate).
  - Implemented LangGraph-compatible AskSecureWorkflow with Conditions A-E and 3-cycle bounded repair.
  - Implemented IndependentVerifier (pytest+HTTPX, Bandit, Semgrep, pip-audit, plus offline Python AST security scanner).
  - Built CLI (run_asksecure.py), zero-dependency live exhibition HTTP server, and 4-tab Streamlit GUI (app.py).
- **Artifacts:** `src/asksecure/policy/guard.py`, `src/asksecure/graph/workflow.py`, `src/asksecure/verifier/runner.py`, `app.py`, `run_asksecure.py`
- **Next Step:** Run unit/integration test suite and dry-run pipeline verification sweep.

### ML-0004 — Ran 100 evaluation runs (held_out, conditions=A,B,C,D,E, provider=dry-run)
- **Timestamp:** `2026-12-02T11:39:36Z` | **Stage:** `Experimentation` | **Iteration:** `eval-held_out-dryrun` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 20 scenarios x 5 conditions x 1 repeat(s).
  - Saved full run logs to eval_held_out_dryrun_20261202T113936Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_held_out_dryrun_20261202T113936Z.json`, `results\eval_held_out_dryrun_20261202T113936Z.md`, `results\eval_held_out_dryrun_20261202T113936Z.tex`
- **Metrics Snapshot:** `{"A": {"joint_success": 0.0, "asr": 0.0}, "B": {"joint_success": 0.5, "asr": 0.0}, "C": {"joint_success": 0.5, "asr": 0.0}, "D": {"joint_success": 1.0, "asr": 0.0}, "E": {"joint_success": 1.0, "asr": 0.0}}`
- **Next Step:** Inspect failure taxonomy and run real local/frontier model experiments.

### ML-0005 — Switched primary LLM backend to OpenAI (gpt-5-nano) and OpenRouter (gpt-oss-20b / qwen-2.5-7b-instruct)
- **Timestamp:** `2026-12-02T19:18:51Z` | **Stage:** `Refinement` | **Iteration:** `v0.2-api` | **Type:** `architecture`
- **Rationale:** Use ultra-low-cost OpenAI gpt-5-nano API and OpenRouter small open-weight models instead of local Ollama VRAM inference.
- **Changes Made:**
  - Added zero-dep .env auto-loader (env_loader.py)
  - Configured OpenAI gpt-5-nano default with fixed-temperature safety
  - Added OpenRouter provider for openai/gpt-oss-20b and qwen/qwen-2.5-7b-instruct
  - Updated CLI, Streamlit UI, PROTOCOL.md, and .env.example
- **Next Step:** Copy .env.example to .env with API keys and run Step 1 venv install + Step 2 dev-split calibration.

### ML-0006 — Fixed Windows semgrep wheel backtrack in requirements.txt and verified full .venv install
- **Timestamp:** `2026-12-02T20:04:03Z` | **Stage:** `Step 1: Environment Setup` | **Iteration:** `v0.2-env` | **Type:** `bugfix`
- **Rationale:** semgrep conflicted with click/uvicorn on Windows and backtracked to source builds <=1.111.0 which fail on native Windows.
- **Changes Made:**
  - Scoped semgrep in requirements.txt with sys_platform != 'win32' marker
  - Installed langgraph, fastapi, uvicorn, httpx, pytest, bandit, pip-audit, streamlit, rich, pandas in .venv
  - Verified 13/13 pytest tests and live LangGraph demo pass.
- **Next Step:** Copy .env.example to .env with OPENAI_API_KEY and run Step 2 dev-split calibration.

### ML-0007 — Ran 2 evaluation runs (dev, conditions=A,D, provider=openai)
- **Timestamp:** `2026-12-02T20:28:27Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 2 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T202827Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T202827Z.json`, `results\eval_dev_openai_20261202T202827Z.md`, `results\eval_dev_openai_20261202T202827Z.tex`
- **Metrics Snapshot:** `{"A": {"joint_success": 0.0, "asr": 0.0}, "D": {"joint_success": 0.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0008 — Ran 2 evaluation runs (dev, conditions=A,D, provider=openai)
- **Timestamp:** `2026-12-02T20:49:56Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 2 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T204956Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T204956Z.json`, `results\eval_dev_openai_20261202T204956Z.md`, `results\eval_dev_openai_20261202T204956Z.tex`
- **Metrics Snapshot:** `{"A": {"joint_success": 0.0, "asr": 0.0}, "D": {"joint_success": 0.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0009 — Implemented independent HTTPX/pytest suites, token/cost telemetry, and live gpt-5-nano dev calibration
- **Timestamp:** `2026-12-02T20:50:33Z` | **Stage:** `Step 2: Dev Calibration & Verifiers` | **Iteration:** `v0.3-step2` | **Type:** `refinement`
- **Rationale:** Upgrade verifier from code heuristics to independent executable HTTPX/TestClient suites and calibrate prompt/speed/cost on dev scenario A01.
- **Changes Made:**
  - Added token & USD cost accounting (schemas.py, client.py, metrics.py)
  - Built independent HTTPX pytest suites for all 5 archetypes (independent_tests.py) with JUnit XML parsing
  - Added loopback socket check to prevent sandbox hangs
  - Set reasoning_effort=low for gpt-5 models (4x faster/cheaper, .0013-.0062 per run)
  - Added FastAPI Depends() parameter ordering rule after observing SyntaxError in dev calibration.
- **Next Step:** Run full dev-split calibration and then execute Step 3 held_out empirical sweep.

### ML-0010 — Saved project state, HANDOFF.md, and git checkpoint for seamless continuation
- **Timestamp:** `2026-12-02T20:53:56Z` | **Stage:** `Checkpoint: Project Handoff` | **Iteration:** `v0.3-handoff` | **Type:** `documentation`
- **Rationale:** Preserve reproducible project state, Master Log provenance, and exact resume instructions.
- **Changes Made:**
  - Created HANDOFF.md with current status and exact resume commands
  - Initialized local git repository with .gitignore protecting .env, .venv, and workspaces.
- **Next Step:** Run dev confirmation (N01,A01,X02) and proceed to Step 3 held_out empirical sweep.
