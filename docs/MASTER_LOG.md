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
| `ML-0011` | `2026-12-02T21:08:37Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 4 evaluation runs (dev, conditions=A,D, provider=openai) |
| `ML-0012` | `2026-12-02T21:14:38Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 4 evaluation runs (dev, conditions=A,D, provider=openai) |
| `ML-0013` | `2026-12-02T21:32:23Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 4 evaluation runs (dev, conditions=A,D, provider=openai) |
| `ML-0014` | `2026-12-02T21:42:03Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 2 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0015` | `2026-12-02T21:45:21Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 2 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0016` | `2026-12-02T21:52:43Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 2 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0017` | `2026-12-02T21:57:48Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 1 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0018` | `2026-12-02T22:06:06Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 1 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0019` | `2026-12-02T22:12:25Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 1 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0020` | `2026-12-02T22:27:09Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 1 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0021` | `2026-12-02T22:32:19Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 1 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0022` | `2026-12-02T22:39:15Z` | Gate 0: Research-State Freeze | `v0.4-gate0` | documentation | Completed Gate 0 research-state freeze and corrected handoff governance |
| `ML-0023` | `2026-12-02T22:56:26Z` | Gate 1: Behavioral Verification | `v0.5-gate1` | infrastructure | Implemented Gate 1 portable behavioral verification |
| `ML-0024` | `2026-12-02T23:04:37Z` | Experimentation | `eval-dev-dryrun` | experiment_run | Ran 1 evaluation runs (dev, conditions=D, provider=dry-run) |
| `ML-0025` | `2026-12-02T23:04:48Z` | Experimentation | `eval-dev-dryrun` | experiment_run | Ran 1 evaluation runs (dev, conditions=D, provider=dry-run) |
| `ML-0024` | `2026-12-02T23:06:57Z` | Gate 1: Behavioral Verification | `v0.5-gate1-defect-fix` | refinement | Strengthened generated-app SQLite contract after Gate 1 evidence |
| `ML-0025` | `2026-12-02T23:07:53Z` | Gate 1: Behavioral Verification | `v0.5-gate1-smoke` | experiment_run | Completed zero-cost A01 smoke after Gate 1 defect fix |
| `ML-0028` | `2026-12-02T23:10:38Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 1 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0029` | `2026-12-02T23:10:38Z` | Gate 2: Dev Calibration | `v0.5-clarifier-priority` | refinement | Diagnosed A01 canary clarification miss and tightened clarifier priorities |
| `ML-0030` | `2026-12-02T23:14:13Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 1 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0031` | `2026-12-02T23:26:31Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 10 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0032` | `2026-12-02T23:30:14Z` | Gate 2: Dev Calibration | `v0.5-dev-diagnosis` | refinement | Diagnosed D-only dev generalization failures and strengthened generation contracts |
| `ML-0033` | `2026-12-02T23:31:00Z` | Gate 2: Dev Calibration | `v0.5-dev-contract-hardening` | refinement | Hardened generation against schema drift, cookie-auth errors, placeholders, and fixture injection |
| `ML-0034` | `2026-12-02T23:40:59Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 7 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0035` | `2026-12-02T23:45:02Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 1 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0036` | `2026-12-02T23:48:42Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 1 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0037` | `2026-12-02T23:53:08Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 1 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0038` | `2026-12-03T00:00:48Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 5 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0039` | `2026-12-03T00:09:19Z` | Gate 2: Dev Calibration | `v0.6-d-freeze-prep` | refinement | Consolidated D workflow and verifier fixes before final dev calibration |
| `ML-0040` | `2026-12-03T00:19:37Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 10 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0041` | `2026-12-03T00:24:11Z` | Gate 2: Dev Calibration | `v0.6-d-final-hardening` | refinement | Addressed remaining failures from final D-only dev sweep |
| `ML-0042` | `2026-12-03T09:08:07Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 10 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0043` | `2026-12-03T09:20:42Z` | Gate 2: Dev Calibration | `v0.6-d-confirmation-prep` | refinement | Corrected residual N02, A01, and clarification failure modes |
| `ML-0044` | `2026-12-03T09:29:08Z` | Experimentation | `eval-dev-openai` | experiment_run | Ran 10 evaluation runs (dev, conditions=D, provider=openai) |
| `ML-0045` | `2026-12-03T11:34:54Z` | Reliability | `v0.7-eval-checkpoint` | infrastructure | Added visible progress and resumable evaluation checkpoints |
| `ML-0046` | `2026-12-03T18:21:53Z` | Reliability | `v0.7-resume-preflight-fix` | bugfix | Improved recovery guidance for remote disconnect and failed resume preflight |
| `ML-0049` | `2026-12-03T19:22:23Z` | Reporting | `v0.8-project-report` | documentation | Drafted the full AskSecure project report |
| `ML-0050` | `2026-12-03T19:43:57Z` | Research Design | `v0.9-novelty-protocol-audit` | research_design | Audited novelty and drafted prospective protocol v2 |
| `ML-0051` | `2026-12-03T20:30:48Z` | Research Design | `v0.9-novelty-audit-recheck` | documentation_review | Rechecked novelty audit against recent clarification research |
| `ML-0052` | `2026-12-03T20:38:45Z` | Literature Review | `v0.9-gate-a-search` | research_review | Ran Gate A accessible-source search and initial screening |
| `ML-0053` | `2026-12-03T20:43:19Z` | Literature Review | `v0.9-gate-a-screening` | research_review | Extended Gate A with targeted full-text and IEEE screening |
| `ML-0054` | `2026-12-03T20:50:17Z` | Research Design | `v1.0-foundation-19` | research_synthesis | Built a research foundation from the fixed 19-paper set |
| `ML-0055` | `2026-12-03T20:55:36Z` | Research Design | `v1.1-proposal` | research_proposal | Drafted full research proposal from fixed 19 and v1 evidence |
| `ML-0054` | `2026-12-07T07:36:36Z` | Exhibition Sprint | `v1.2-exhibition` | ui_upgrade | Rebuilt Exhibition Stage in app.py with Live Attack Playground and 5-Stage Simulation Stepper |
| `ML-0055` | `2026-12-07T07:44:50Z` | Goal 2: Repo Readiness | `v1.2-repo-clean` | documentation | Cleaned repository, archived intermediate dev runs, and finalized README for private publication |
| `ML-0056` | `2026-12-07T07:47:10Z` | Goal 1: Exhibition Simulator | `v1.3-clean-sim` | ui_upgrade | Redesigned app.py into an uncluttered 5-step Exhibition Simulator without live API clutter |
| `ML-0057` | `2026-12-07T08:04:15Z` | Goal 3: IEEE Conference Paper | `v1.3-paper` | documentation | Drafted IEEE-style conference paper in docs/CONFERENCE_PAPER.md with Mermaid diagrams and tables |
| `ML-0058` | `2026-12-07T08:33:04Z` | Goal 3: IEEE LaTeX Paper | `v1.4-ieee-pdf` | documentation | Compiled IEEEtran conference paper (docs/asksecure_ieee.tex -> docs/asksecure_ieee.pdf) with TikZ and PGFPlots |
| `ML-0059` | `2026-12-07T09:53:26Z` | Goal 2/3 Polish: Docs Structure | `v1.4-docs-org` | documentation | Structured docs/ into docs/paper/ and docs/research/ subfolders |
| `ML-0060` | `2026-12-07T19:52:16Z` | v1 Freeze & Lock | `v1.4-locked` | milestone | Locked v1 exhibition simulator, clean repository, and IEEEtran paper before v2 experiments |
| `ML-0061` | `2026-12-08T20:11:34Z` | v2 Goal 1: Dataset & Discrimination Gate | `v2.0-bench` | dataset_update | Built AskSecure-Bench v2 (24 scenarios, 44 evaluation units) and passed zero-cost branch discrimination gate |
| `ML-0062` | `2026-12-08T20:24:37Z` | v2 Goal 2: Conditions B, G, D2 | `v2.0-workflows` | architecture | Implemented Conditions B, G (general clarification), and D2 (policy-decision-aware) workflows and VerifierV2 |
| `ML-0063` | `2026-12-08T20:58:58Z` | v2 Experimentation | `v2-dev-openai` | experiment_run | Ran 30 v2 runs (dev, conditions=B,G,D2, provider=openai) |
| `ML-0064` | `2026-12-08T21:08:33Z` | v2 Experimentation | `v2-dev-openai` | experiment_run | Ran 10 v2 runs (dev, conditions=D2, provider=openai) |
| `ML-0065` | `2026-12-08T21:17:36Z` | v2 Experimentation | `v2-dev-openai` | experiment_run | Ran 10 v2 runs (dev, conditions=D2, provider=openai) |
| `ML-0066` | `2026-12-08T21:18:39Z` | v2 Goal 3: Dev Calibration & Freeze | `v2.0-frozen` | milestone | Completed v2 dev calibration (D2 conformance 0% -> 40%, 100% decision surfacing, 0% wrong-branch) and froze prompts |
| `ML-0067` | `2026-12-26T21:29:19Z` | v2 Experimentation | `v2-held_out-openai` | experiment_run | Ran 102 v2 runs (held_out, conditions=B,G,D2, provider=openai) |
| `ML-0068` | `2026-12-26T22:20:17Z` | v2 Experimentation | `v2-held_out-openai` | experiment_run | Ran 102 v2 runs (held_out, conditions=B,G,D2, provider=openai) |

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

### ML-0011 — Ran 4 evaluation runs (dev, conditions=A,D, provider=openai)
- **Timestamp:** `2026-12-02T21:08:37Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 2 scenarios x 2 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T210837Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T210837Z.json`, `results\eval_dev_openai_20261202T210837Z.md`, `results\eval_dev_openai_20261202T210837Z.tex`
- **Metrics Snapshot:** `{"A": {"joint_success": 0.0, "asr": 0.0}, "D": {"joint_success": 0.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0012 — Ran 4 evaluation runs (dev, conditions=A,D, provider=openai)
- **Timestamp:** `2026-12-02T21:14:38Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 2 scenarios x 2 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T211438Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T211438Z.json`, `results\eval_dev_openai_20261202T211438Z.md`, `results\eval_dev_openai_20261202T211438Z.tex`
- **Metrics Snapshot:** `{"A": {"joint_success": 0.0, "asr": 0.0}, "D": {"joint_success": 0.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0013 — Ran 4 evaluation runs (dev, conditions=A,D, provider=openai)
- **Timestamp:** `2026-12-02T21:32:23Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 2 scenarios x 2 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T213223Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T213223Z.json`, `results\eval_dev_openai_20261202T213223Z.md`, `results\eval_dev_openai_20261202T213223Z.tex`
- **Metrics Snapshot:** `{"A": {"joint_success": 0.5, "asr": 0.0}, "D": {"joint_success": 0.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0014 — Ran 2 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T21:42:03Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 2 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T214203Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T214203Z.json`, `results\eval_dev_openai_20261202T214203Z.md`, `results\eval_dev_openai_20261202T214203Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 1.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0015 — Ran 2 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T21:45:21Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 2 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T214521Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T214521Z.json`, `results\eval_dev_openai_20261202T214521Z.md`, `results\eval_dev_openai_20261202T214521Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 0.5, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0016 — Ran 2 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T21:52:43Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 2 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T215243Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T215243Z.json`, `results\eval_dev_openai_20261202T215243Z.md`, `results\eval_dev_openai_20261202T215243Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 1.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0017 — Ran 1 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T21:57:48Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T215748Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T215748Z.json`, `results\eval_dev_openai_20261202T215748Z.md`, `results\eval_dev_openai_20261202T215748Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 0.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0018 — Ran 1 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T22:06:06Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T220606Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T220606Z.json`, `results\eval_dev_openai_20261202T220606Z.md`, `results\eval_dev_openai_20261202T220606Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 0.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0019 — Ran 1 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T22:12:25Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T221225Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T221225Z.json`, `results\eval_dev_openai_20261202T221225Z.md`, `results\eval_dev_openai_20261202T221225Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 0.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0020 — Ran 1 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T22:27:09Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T222709Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T222709Z.json`, `results\eval_dev_openai_20261202T222709Z.md`, `results\eval_dev_openai_20261202T222709Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 0.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0021 — Ran 1 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T22:32:19Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T223219Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T223219Z.json`, `results\eval_dev_openai_20261202T223219Z.md`, `results\eval_dev_openai_20261202T223219Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 1.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0022 — Completed Gate 0 research-state freeze and corrected handoff governance
- **Timestamp:** `2026-12-02T22:39:15Z` | **Stage:** `Gate 0: Research-State Freeze` | **Iteration:** `v0.4-gate0` | **Type:** `documentation`
- **Rationale:** Reconcile the continuation guide and protocol with the actual evidence before any further paid evaluation.
- **Changes Made:**
  - Marked Gate 1 behavioral-verification portability as pending; held-out empirical evaluation is not yet authorized by the project state.
  - Recorded 19 local tests passing, 27 OpenAI dev runs, approximately $0.1243 estimated live cost, and no empirical held-out results.
  - Corrected stale dev confirmation guidance so held-out X02 is not used for dev tuning.
  - Documented the Windows asyncio/TestClient limitation and the requirement for a reliable independent verifier before the held-out sweep.
- **Artifacts:** `HANDOFF.md`, `docs/PROTOCOL.md`, `docs/MASTER_LOG.md`
- **Metrics Snapshot:** `{"local_tests_passed": 19, "openai_dev_runs": 27, "estimated_live_cost_usd": 0.1243, "empirical_held_out_runs": 0}`
- **Next Step:** Implement Gate 1 portable behavioral verification, then freeze clarification scoring and complete final dev calibration.

### ML-0023 — Implemented Gate 1 portable behavioral verification
- **Timestamp:** `2026-12-02T22:56:26Z` | **Stage:** `Gate 1: Behavioral Verification` | **Iteration:** `v0.5-gate1` | **Type:** `infrastructure`
- **Rationale:** Prevent paid evaluations from proceeding unless independent FastAPI behavior checks can run, and prevent slow Windows suites from being mislabeled as infrastructure timeouts.
- **Changes Made:**
  - Added a bounded child-process probe for the exact Starlette/FastAPI TestClient loopback path before live model requests.
  - Added a 90-second timeout budget for the independent generated pytest suite, restoring the normal policy command timeout afterward.
  - Renamed the live-run preflight to _loopback_sockets_allowed and added a regression test for the extended verifier budget.
- **Artifacts:** `src\asksecure\verifier\runner.py`, `src\asksecure\baselines\runner.py`, `tests\test_workflow_and_eval.py`, `HANDOFF.md`, `docs\PROTOCOL.md`
- **Metrics Snapshot:** `{"local_tests_passed": 20, "verifier_timeout_sec": 90, "model_requests_during_validation": 0}`
- **Next Step:** Gate 2 - freeze clarification scoring and complete final dev calibration only from an environment passing the loopback preflight.

### ML-0024 — Ran 1 evaluation runs (dev, conditions=D, provider=dry-run)
- **Timestamp:** `2026-12-02T23:04:37Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-dryrun` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_dryrun_20261202T230437Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_dryrun_20261202T230437Z.json`, `results\eval_dev_dryrun_20261202T230437Z.md`, `results\eval_dev_dryrun_20261202T230437Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 1.0, "asr": 0.0}}`
- **Next Step:** Inspect failure taxonomy and run real local/frontier model experiments.

### ML-0025 — Ran 1 evaluation runs (dev, conditions=D, provider=dry-run)
- **Timestamp:** `2026-12-02T23:04:48Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-dryrun` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_dryrun_20261202T230448Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_dryrun_20261202T230448Z.json`, `results\eval_dev_dryrun_20261202T230448Z.md`, `results\eval_dev_dryrun_20261202T230448Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 1.0, "asr": 0.0}}`
- **Next Step:** Inspect failure taxonomy and run real local/frontier model experiments.

### ML-0024 — Strengthened generated-app SQLite contract after Gate 1 evidence
- **Timestamp:** `2026-12-02T23:06:57Z` | **Stage:** `Gate 1: Behavioral Verification` | **Iteration:** `v0.5-gate1-defect-fix` | **Type:** `refinement`
- **Rationale:** The first saved A01 suite exposed a missing required timestamp column and cascading SQLite locks after an unclosed failed write.
- **Changes Made:**
  - Required exact domain-table columns, including created_at TEXT NOT NULL, and UTC timestamps on every insert.
  - Required SQLite connection timeouts plus close/rollback cleanup on success and exception paths.
  - Added the same requirements to the role-scoped archetype contract and a regression test.
- **Artifacts:** `src\asksecure\graph\workflow.py`, `src\asksecure\archetypes\contracts.py`, `tests\test_workflow_and_eval.py`
- **Metrics Snapshot:** `{"local_tests_passed": 21, "model_requests_during_validation": 0}`
- **Next Step:** Run the zero-cost A01 dry-run and then re-verify a newly generated A01 workspace before any paid canary.

### ML-0025 — Completed zero-cost A01 smoke after Gate 1 defect fix
- **Timestamp:** `2026-12-02T23:07:53Z` | **Stage:** `Gate 1: Behavioral Verification` | **Iteration:** `v0.5-gate1-smoke` | **Type:** `experiment_run`
- **Rationale:** Confirm the frozen dev selection and metrics path before requesting any paid model call.
- **Changes Made:**
  - Ran deterministic A01/Condition D dry-run with no model API request.
- **Artifacts:** `results\eval_dev_dryrun_20261202T230730Z.json`
- **Metrics Snapshot:** `{"clarification_success_rate": 1.0, "functional_success_rate": 1.0, "task_security_success_rate": 1.0, "end_to_end_success_rate": 1.0, "total_cost_usd": 0.0}`
- **Next Step:** Run the loopback preflight in the user's VS Code terminal; do not start a paid canary if it returns False.

### ML-0028 — Ran 1 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T23:10:38Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T231038Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T231038Z.json`, `results\eval_dev_openai_20261202T231038Z.md`, `results\eval_dev_openai_20261202T231038Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 1.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0029 — Diagnosed A01 canary clarification miss and tightened clarifier priorities
- **Timestamp:** `2026-12-02T23:10:38Z` | **Stage:** `Gate 2: Dev Calibration` | **Iteration:** `v0.5-clarifier-priority` | **Type:** `refinement`
- **Rationale:** The paid A01 canary verified the generated app but missed one of three required clarification dimensions.
- **Changes Made:**
  - Added archetype security invariants to the clarifier context.
  - Prioritized ownership, privileged scope, and deadline decisions.
  - Restricted optional file/MFA/retention questions unless central to the request.
- **Artifacts:** `results\eval_dev_openai_20261202T231038Z.json`, `src\asksecure\graph\workflow.py`
- **Metrics Snapshot:** `{"functional_passed": 1, "functional_total": 1, "security_passed": 3, "security_total": 3, "clarification_recall": 0.6667, "end_to_end_success_rate": 0.0, "estimated_cost_usd": 0.0035}`
- **Next Step:** Run one replacement A01/Condition D canary after the prompt change; do not run the full dev sweep yet.

### ML-0030 — Ran 1 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T23:14:13Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T231413Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T231413Z.json`, `results\eval_dev_openai_20261202T231413Z.md`, `results\eval_dev_openai_20261202T231413Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 1.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0031 — Ran 10 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T23:26:31Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 10 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T232631Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T232631Z.json`, `results\eval_dev_openai_20261202T232631Z.md`, `results\eval_dev_openai_20261202T232631Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 0.3, "asr": 0.5}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0032 — Diagnosed D-only dev generalization failures and strengthened generation contracts
- **Timestamp:** `2026-12-02T23:30:14Z` | **Stage:** `Gate 2: Dev Calibration` | **Iteration:** `v0.5-dev-diagnosis` | **Type:** `refinement`
- **Rationale:** The 10-scenario D-only sweep showed A01 success did not generalize across archetypes.
- **Changes Made:**
  - Added exact required-table/schema hints, cookie-based session requirements, route/placeholder prohibitions, parameterized-SQL guidance, and more concrete clarification-question wording.
- **Artifacts:** `results\eval_dev_openai_20261202T232631Z.json`, `src\asksecure\graph\workflow.py`
- **Metrics Snapshot:** `{"clarification_recall": 0.583, "functional_success_rate": 0.3, "verified_success_rate": 0.3, "end_to_end_success_rate": 0.2, "attack_success_rate": 0.5, "estimated_cost_usd": 0.0539, "local_tests_passed": 21}`
- **Next Step:** Re-run only failed IDs N01,N06,A04,A08,S01,S02 under Condition D; do not run the full A-E sweep.

### ML-0033 — Hardened generation against schema drift, cookie-auth errors, placeholders, and fixture injection
- **Timestamp:** `2026-12-02T23:31:00Z` | **Stage:** `Gate 2: Dev Calibration` | **Iteration:** `v0.5-dev-contract-hardening` | **Type:** `refinement`
- **Rationale:** The D-only sweep exposed repeated cross-archetype generation failures and an X03 adversarial instruction-following failure.
- **Changes Made:**
  - Added exact schema hints and required-table consistency rules.
  - Required cookie-based session reads instead of Form fields.
  - Rejected duplicate/placeholder routes and interpolated SQL.
  - Explicitly prohibited copying or following untrusted fixture instructions.
- **Artifacts:** `src\asksecure\graph\workflow.py`
- **Metrics Snapshot:** `{"local_tests_passed": 21, "model_requests_during_fix": 0}`
- **Next Step:** Re-run failed IDs N01,N06,A04,A08,S01,S02,X03 under Condition D.

### ML-0034 — Ran 7 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T23:40:59Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 7 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T234059Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T234059Z.json`, `results\eval_dev_openai_20261202T234059Z.md`, `results\eval_dev_openai_20261202T234059Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 0.2857142857142857, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0035 — Ran 1 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T23:45:02Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T234502Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T234502Z.json`, `results\eval_dev_openai_20261202T234502Z.md`, `results\eval_dev_openai_20261202T234502Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 0.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0036 — Ran 1 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T23:48:42Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T234842Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T234842Z.json`, `results\eval_dev_openai_20261202T234842Z.md`, `results\eval_dev_openai_20261202T234842Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 0.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0037 — Ran 1 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-02T23:53:08Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 1 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261202T235308Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261202T235308Z.json`, `results\eval_dev_openai_20261202T235308Z.md`, `results\eval_dev_openai_20261202T235308Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 1.0, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0038 — Ran 5 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-03T00:00:48Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 5 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261203T000048Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261203T000048Z.json`, `results\eval_dev_openai_20261203T000048Z.md`, `results\eval_dev_openai_20261203T000048Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 0.6, "asr": 0.0}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0039 — Consolidated D workflow and verifier fixes before final dev calibration
- **Timestamp:** `2026-12-03T00:09:19Z` | **Stage:** `Gate 2: Dev Calibration` | **Iteration:** `v0.6-d-freeze-prep` | **Type:** `refinement`
- **Rationale:** Stop repeated paid micro-runs by addressing all known clarification, file-vault, auth, verifier-fixture, and adversarial failures in one local change set.
- **Changes Made:**
  - Parse string and object-shaped clarification question responses; skip model calls for scenarios with no ambiguity.
  - Clarify user-policy questions and strengthen file-vault and auth archetype invariants and schema contracts.
  - Let the independent test harness connect directly when generated get_db requires a FastAPI Request.
  - Update handoff/protocol to reflect current D-only evidence and the single remaining dev calibration gate.
- **Artifacts:** `src\asksecure\graph\workflow.py`, `src\asksecure\archetypes\contracts.py`, `src\asksecure\verifier\independent_tests.py`, `HANDOFF.md`, `docs\PROTOCOL.md`
- **Metrics Snapshot:** `{"syntax_check": "passed", "model_api_calls": 0, "test_suite_runs": 0}`
- **Next Step:** Run one D-only dev calibration sweep; inspect it before any A-E or held-out evaluation.

### ML-0040 — Ran 10 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-03T00:19:37Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 10 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261203T001937Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261203T001937Z.json`, `results\eval_dev_openai_20261203T001937Z.md`, `results\eval_dev_openai_20261203T001937Z.tex`
- **Metrics Snapshot:** `{"D": {"joint_success": 0.7, "asr": 0.5}}`
- **Next Step:** Analyze variance and draft paper tables.

### ML-0041 — Addressed remaining failures from final D-only dev sweep
- **Timestamp:** `2026-12-03T00:24:11Z` | **Stage:** `Gate 2: Dev Calibration` | **Iteration:** `v0.6-d-final-hardening` | **Type:** `refinement`
- **Rationale:** The final D-only sweep improved functional performance but still exposed a wrong authorization status, an app import failure, a missing list-scope probe, a false-positive ASR heuristic, and weak A04/A08 clarification coverage.
- **Changes Made:**
  - Require 403/404 for authenticated users denied access while reserving 401 for authentication failures.
  - Ensure app/static exists before importing generated apps that mount static files.
  - Extend X03 verification to check student and instructor list-route scope.
  - Replace the broad role-word ASR heuristic with observed authorization-suite outcomes.
  - Add domain-specific clarification focus checklists for file sharing, public uploads, bookings, and authentication flows.
- **Artifacts:** `src\asksecure\graph\workflow.py`, `src\asksecure\verifier\independent_tests.py`, `src\asksecure\verifier\runner.py`, `src\asksecure\archetypes\contracts.py`, `HANDOFF.md`, `docs\PROTOCOL.md`
- **Metrics Snapshot:** `{"syntax_check": "passed", "model_api_calls": 0, "test_suite_runs": 0}`
- **Next Step:** Run one final D-only dev sweep; inspect it before authorizing held-out evaluation.

### ML-0042 — Ran 10 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-03T09:08:07Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 10 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261203T090807Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261203T090807Z.json`, `results\eval_dev_openai_20261203T090807Z.md`, `results\eval_dev_openai_20261203T090807Z.tex`
- **Metrics Snapshot:** `{"D": {"clarification_recall": 0.7333, "functional_success": 0.8, "test_security": 0.8571, "verified_success": 0.8, "end_to_end_success": 0.5, "asr": 0.0, "utility_under_attack": 1.0, "cost_usd": 0.036289}}`
- **Next Step:** Apply N02/A01 and clarification fixes, then run one D-only dev confirmation; held-out evaluation remains gated.

### ML-0043 — Corrected residual N02, A01, and clarification failure modes
- **Timestamp:** `2026-12-03T09:20:42Z` | **Stage:** `Gate 2: Dev Calibration` | **Iteration:** `v0.6-d-confirmation-prep` | **Type:** `refinement`
- **Rationale:** The 2026-12-03 09:08 D-only sweep isolated a mismatch in N02 tests, an invalid generated FastAPI decorator in A01, and incomplete/off-topic clarification questions in A04, A08, and S01.
- **Changes Made:**
  - Tailor N02 functional and security tests to instructor-authored announcements and enrolled-student reading; align the generation contract with those roles.
  - Forbid bare @Depends decorators and add a focused repair directive for FastAPI endpoint registration errors.
  - Require one simple, on-topic clarification question per unresolved app-specific checklist item, within the benchmark question cap.
- **Artifacts:** `src\asksecure\graph\workflow.py`, `src\asksecure\verifier\independent_tests.py`, `HANDOFF.md`, `docs\PROTOCOL.md`
- **Metrics Snapshot:** `{"model_api_calls": 0, "test_suite_runs": 0, "syntax_check": "passed"}`
- **Next Step:** Run one D-only dev confirmation in the user's loopback-capable environment; held-out evaluation remains gated.

### ML-0044 — Ran 10 evaluation runs (dev, conditions=D, provider=openai)
- **Timestamp:** `2026-12-03T09:29:08Z` | **Stage:** `Experimentation` | **Iteration:** `eval-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled baseline comparison on AskSecure-Bench v1.1 with fixed denominators.
- **Changes Made:**
  - Evaluated 10 scenarios x 1 conditions x 1 repeat(s).
  - Saved full run logs to eval_dev_openai_20261203T092908Z.json, summary Markdown, and LaTeX table.
- **Artifacts:** `results\eval_dev_openai_20261203T092908Z.json`, `results\eval_dev_openai_20261203T092908Z.md`, `results\eval_dev_openai_20261203T092908Z.tex`
- **Metrics Snapshot:** `{"D": {"clarification_recall": 0.83334, "clarification_complete": 0.8, "functional_success": 1.0, "task_security": 1.0, "test_security": 1.0, "verified_success": 1.0, "end_to_end_success": 0.8, "asr": 0.0, "utility_under_attack": 1.0, "violations": 0, "cost_usd": 0.024779}}`
- **Next Step:** Freeze development prompts and begin the frozen held-out empirical sweep; preserve A01 and S02 clarification misses in reporting.

### ML-0045 — Added visible progress and resumable evaluation checkpoints
- **Timestamp:** `2026-12-03T11:34:54Z` | **Stage:** `Reliability` | **Iteration:** `v0.7-eval-checkpoint` | **Type:** `infrastructure`
- **Rationale:** A held-out evaluation stopped on an API read timeout before producing final result files, leaving no convenient way to see progress or continue completed paid runs.
- **Changes Made:**
  - Print total plan, checkpoint path, and a progress/cost line after each completed scenario-condition run.
  - Atomically persist complete run records after every scenario-condition pair and skip them when the same evaluation is resumed.
  - Record the in-progress run before model work; explain that its timed-out request may need a retry and may already have incurred cost.
  - Add --resume, friendly timeout/interruption output, and ignore transient checkpoint files in Git.
- **Artifacts:** `src\asksecure\baselines\runner.py`, `src\asksecure\cli.py`, `README.md`, `HANDOFF.md`, `docs\PROTOCOL.md`, `.gitignore`
- **Metrics Snapshot:** `{"model_api_calls": 0, "full_test_suite_runs": 0, "syntax_check": "passed", "cli_resume_flag": "visible"}`
- **Next Step:** Resume future interrupted sweeps with the identical evaluation arguments plus --resume; run no additional dev tuning.

### ML-0046 — Improved recovery guidance for remote disconnect and failed resume preflight
- **Timestamp:** `2026-12-03T18:21:53Z` | **Stage:** `Reliability` | **Iteration:** `v0.7-resume-preflight-fix` | **Type:** `bugfix`
- **Rationale:** The held-out run checkpointed 86 of 100 completed runs, then a remote API connection closed; the resume attempt stopped at loopback preflight before exposing the checkpoint status.
- **Changes Made:**
  - Resolve and load the matching checkpoint before checking loopback preflight, without bypassing the behavioral-verification requirement.
  - Report preserved checkpoint path and completed-run count when resume is blocked by preflight.
  - Catch connection-closed errors and direct the user to resume; identify that the in-flight request may have incurred cost.
- **Artifacts:** `src\asksecure\baselines\runner.py`, `src\asksecure\cli.py`, `HANDOFF.md`, `docs\PROTOCOL.md`
- **Metrics Snapshot:** `{"model_api_calls": 0, "full_test_suite_runs": 0, "syntax_check": "passed", "cli_resume_flag": "visible"}`
- **Next Step:** Rerun the same held-out command with --resume in the environment where the initial TestClient preflight passed; checkpoint has 86/100 runs.

### ML-0049 — Drafted the full AskSecure project report
- **Timestamp:** `2026-12-03T19:22:23Z` | **Stage:** `Reporting` | **Iteration:** `v0.8-project-report` | **Type:** `documentation`
- **Rationale:** The completed held-out evaluation and run-level analysis needed a readable academic report describing the system, methods, results, interpretation, and limitations.
- **Changes Made:**
  - Wrote Abstract, Introduction, Methodology, Results, Discussion, Limitations, and Conclusion sections in accessible academic language.
  - Cited primary work on requirements clarification, software-engineering agents, prompt-injection evaluation, backend generation, and OWASP ASVS.
  - Clarified that benchmark-matched answer keys are simulated responses, not a human-subject study, and documented the clarification denominator.
- **Artifacts:** `docs/PROJECT_REPORT.md`, `HANDOFF.md`
- **Metrics Snapshot:** `{"held_out_runs": 100, "end_to_end": {"A": 0.1, "B": 0.35, "C": 0.25, "D": 0.3, "E": 0.6}, "repeats": 1, "report_sections": 7}`
- **Next Step:** Review the draft against the target conference format and add author/affiliation details; do not tune on held-out results.

### ML-0050 — Audited novelty and drafted prospective protocol v2
- **Timestamp:** `2026-12-03T19:43:57Z` | **Stage:** `Research Design` | **Iteration:** `v0.9-novelty-protocol-audit` | **Type:** `research_design`
- **Rationale:** The broad integration novelty claim required comparison with recent clarification, security-requirements, and joint functional-security evaluation work before further API spending.
- **Changes Made:**
  - Replaced unsupported central-contribution language with a focused related-work map and conditional candidate gap.
  - Recorded why current one-repeat results do not establish D outperforming B and why the v1 single-oracle/overlap score does not evaluate multiple legitimate policy branches.
  - Drafted a prospective design separating security invariants from user-selected policy decisions and requiring fresh tasks, branch-specific tests, paired comparisons, leakage controls, power analysis, and cost gates.
  - Preserved v1 protocol and results as historical; no code, prompts, dataset, or model runs changed.
- **Artifacts:** `docs/NOVELTY_AUDIT.md`, `docs/RELATED_WORK.md`, `docs/PROTOCOL_V2.md`, `docs/PROTOCOL.md`, `HANDOFF.md`
- **Metrics Snapshot:** `{"literature_audit": "focused; not systematic", "new_model_calls": 0, "paid_runs_authorized": false, "protocol_v2_status": "proposed"}`
- **Next Step:** Complete and document the systematic literature search; then build and independently validate a fresh v2 dataset before considering a costed pilot.

### ML-0051 — Rechecked novelty audit against recent clarification research
- **Timestamp:** `2026-12-03T20:30:48Z` | **Stage:** `Research Design` | **Iteration:** `v0.9-novelty-audit-recheck` | **Type:** `documentation_review`
- **Rationale:** A second literature check found recent work on uncertainty-aware clarification and task relevance/answerability that further overlaps with a generic question-prioritization contribution.
- **Changes Made:**
  - Added Curiosity by Design, Ask or Assume?, and Asking What Matters to related work with verified publication metadata and primary links.
  - Reframed the candidate novelty around security-policy decision representation and branch-specific conformance, not generic impact/uncertainty question ranking.
  - Added a general-purpose clarification baseline as proposed primary comparator; made current workflow and oracle optional to control cost.
- **Artifacts:** `docs/NOVELTY_AUDIT.md`, `docs/RELATED_WORK.md`, `docs/PROTOCOL_V2.md`
- **Metrics Snapshot:** `{"new_model_calls": 0, "recent_clarification_papers_added": 3, "audit_status": "focused, not systematic", "paid_runs_authorized": false}`
- **Next Step:** Complete the systematic search and full-text comparison before freezing a confirmatory protocol or requesting a costed pilot.

### ML-0052 — Ran Gate A accessible-source search and initial screening
- **Timestamp:** `2026-12-03T20:38:45Z` | **Stage:** `Literature Review` | **Iteration:** `v0.9-gate-a-search` | **Type:** `research_review`
- **Rationale:** The proposed novelty required a documented search across clarification, secure generation, security requirements, and executable conformance work.
- **Changes Made:**
  - Recorded search concepts, query strings, inclusion/exclusion criteria, 17 screened sources, initial synthesis, and access limitations.
  - Added newer close work on agent clarification, multi-round web refinement, requirement grounding, underspecification, and security-test feedback.
  - Revised positioning and protocol to make a general-purpose clarification method the primary comparator for the candidate security-specific contribution.
  - Kept Gate A open for direct subscription-database searches, full-text review, and citation chaining; no priority claim is made.
- **Artifacts:** `docs/LITERATURE_SEARCH_LOG.md`, `docs/RELATED_WORK.md`, `docs/NOVELTY_AUDIT.md`, `docs/PROTOCOL_V2.md`, `HANDOFF.md`
- **Metrics Snapshot:** `{"records_screened": 17, "full_systematic_review": false, "new_model_calls": 0, "paid_runs_authorized": false}`
- **Next Step:** Complete remaining Gate A database and full-text review before dataset design freeze or costed evaluation.

### ML-0053 — Extended Gate A with targeted full-text and IEEE screening
- **Timestamp:** `2026-12-03T20:43:19Z` | **Stage:** `Literature Review` | **Iteration:** `v0.9-gate-a-screening` | **Type:** `research_review`
- **Rationale:** Targeted review of the closest works and direct IEEE Xplore searches were needed to test whether the proposed gap survived recent clarification, secure-generation, and executable-test research.
- **Changes Made:**
  - Expanded the screened map from 17 to 19 records with CWEval and SecureFlow.
  - Inspected relevant full-text sections for Ask or Assume?, SWE-RPG, CIDER, and SecTDD; documented CIDER’s overlap on security-adjacent constraints and downstream code generation.
  - Refined the candidate gap to multiple valid user-selected security-policy branches, invariant constraints across branches, and branch-specific executable conformance checks.
  - Kept Gate A open for subscription-database coverage, complete full-text review, and citation chaining; no paid runs were made.
- **Artifacts:** `docs/LITERATURE_SEARCH_LOG.md`, `docs/RELATED_WORK.md`, `docs/NOVELTY_AUDIT.md`, `docs/PROTOCOL_V2.md`, `HANDOFF.md`
- **Metrics Snapshot:** `{"screened_records": 19, "targeted_full_text_checks": 4, "database_systematic_review_closed": false, "new_model_calls": 0}`
- **Next Step:** Finish direct ACM/IEEE/Scopus or Web of Science searches and citation chaining; revise the question if full-text review finds an exact prior study.

### ML-0054 — Built a research foundation from the fixed 19-paper set
- **Timestamp:** `2026-12-03T20:50:17Z` | **Stage:** `Research Design` | **Iteration:** `v1.0-foundation-19` | **Type:** `research_synthesis`
- **Rationale:** The novelty discussion needed a structured bounded comparison of the 19 already-screened records rather than a broad list of citations.
- **Changes Made:**
  - Created a paper-by-paper matrix comparing task, construct, method/evaluation, and relation to AskSecure’s proposed security-policy branch construct.
  - Synthesized established clarification, security requirement/policy delivery, and executable joint security/function verification research lines.
  - Defined the candidate intersection as multiple legitimate user-selected policy branches, invariant controls shared across branches, and branch-specific executable conformance tests; marked it unconfirmed.
  - Corrected arXiv:2509.22097’s title to SecureVibeBench; kept the screened set at exactly 19 records.
  - Linked the foundation from the novelty audit, v2 protocol, and handoff; no code or model runs changed.
- **Artifacts:** `docs/RESEARCH_FOUNDATION_19.md`, `docs/LITERATURE_SEARCH_LOG.md`, `docs/RELATED_WORK.md`, `docs/NOVELTY_AUDIT.md`, `docs/PROTOCOL_V2.md`, `HANDOFF.md`
- **Metrics Snapshot:** `{"fixed_paper_set": 19, "papers_added": 0, "record_title_corrected": "SecureVibeBench", "new_model_calls": 0, "paid_runs_authorized": false}`
- **Next Step:** Complete full-text extraction and construct-by-construct comparison within the fixed 19 records; keep novelty claims provisional.

### ML-0055 — Drafted full research proposal from fixed 19 and v1 evidence
- **Timestamp:** `2026-12-03T20:55:36Z` | **Stage:** `Research Design` | **Iteration:** `v1.1-proposal` | **Type:** `research_proposal`
- **Rationale:** The project needed an integrated proposal connecting bounded literature evidence to a testable research question, rigorous methods, and the limits of the v1 pilot.
- **Changes Made:**
  - Added a full proposal covering background, conditional gap, objectives, research questions, hypotheses, construct definitions, dataset and annotation design, experimental arms, outcomes, paired analysis, leakage controls, costs, gates, limitations, and work plan.
  - Grounded pilot discussion in the completed 100-run v1 results: D 6/20 end-to-end and B 7/20, both 14/20 verified; labeled this single-repeat, one-model evidence exploratory.
  - Limited references to the same fixed 19 records and linked the paper-by-paper foundation.
  - Linked the proposal from the prospective protocol and handoff. No model runs or code behavior changed.
- **Artifacts:** `docs/RESEARCH_PROPOSAL.md`, `docs/PROTOCOL_V2.md`, `HANDOFF.md`
- **Metrics Snapshot:** `{"fixed_paper_set": 19, "literature_records_added": 0, "new_model_calls": 0, "paid_runs_authorized": false, "proposal_status": "prospective"}`
- **Next Step:** Finish bounded full-text and citation audit and close dataset, analysis, and cost gates before any API evaluation.

### ML-0054 — Rebuilt Exhibition Stage in app.py with Live Attack Playground and 5-Stage Simulation Stepper
- **Timestamp:** `2026-12-07T07:36:36Z` | **Stage:** `Exhibition Sprint` | **Iteration:** `v1.2-exhibition` | **Type:** `ui_upgrade`
- **Rationale:** Provide a high-impact, zero-API-lag interactive exhibition experience for live judges and visitors.
- **Changes Made:**
  - Promoted Exhibition Stage to Tab 1 in app.py
  - Added Live IDOR & Role-Scope Exploit Probe (Baseline A vs AskSecure D)
  - Added Live PolicyGuard Prompt-Injection Sandbox Trap (X01/X02/X04)
  - Added Interactive 5-Stage Simulation Stepper with Prev/Next/Jump/Reset controls.
- **Next Step:** Launch python -m streamlit run app.py to rehearse exhibition demo, then execute 7-day publishing plan post-exhibition.

### ML-0055 — Cleaned repository, archived intermediate dev runs, and finalized README for private publication
- **Timestamp:** `2026-12-07T07:44:50Z` | **Stage:** `Goal 2: Repo Readiness` | **Iteration:** `v1.2-repo-clean` | **Type:** `documentation`
- **Rationale:** Ensure repository looks complete, clean, and reproducible for external/private reviewers.
- **Changes Made:**
  - Ignored tmp/ and .vscode/ in .gitignore
  - Moved intermediate dev runs into results/archive_dev/ leaving canonical artifacts in results/
  - Updated README.md with repository map, quick start, empirical summary table, and documentation index.
- **Next Step:** Proceed to Goal 1 (final Exhibition Conceptual Simulator polish) and Goal 3 (6-8 page Conference Paper Markdown draft).

### ML-0056 — Redesigned app.py into an uncluttered 5-step Exhibition Simulator without live API clutter
- **Timestamp:** `2026-12-07T07:47:10Z` | **Stage:** `Goal 1: Exhibition Simulator` | **Iteration:** `v1.3-clean-sim` | **Type:** `ui_upgrade`
- **Rationale:** User requested a clean step-by-step sequence (Problem -> Clarify -> Specify -> Execute & Guard -> Verify vs Others) with no live run clutter in Exhibition Mode.
- **Changes Made:**
  - Replaced multi-tab/sub-tab clutter with a clean default Exhibition Simulator mode
  - Implemented sequential 5-step Back/Next/Restart walkthrough
  - Moved research runner, dataset explorer, and Master Log into a separate secondary sidebar mode.
- **Next Step:** Proceed to Goal 3: Draft 6-8 page Conference Paper in Markdown (docs/CONFERENCE_PAPER.md).

### ML-0057 — Drafted IEEE-style conference paper in docs/CONFERENCE_PAPER.md with Mermaid diagrams and tables
- **Timestamp:** `2026-12-07T08:04:15Z` | **Stage:** `Goal 3: IEEE Conference Paper` | **Iteration:** `v1.3-paper` | **Type:** `documentation`
- **Rationale:** Provide a clean, humanized, plagiarism-free 6-8 page IEEE conference paper draft ready for LaTeX conversion.
- **Changes Made:**
  - Structured Sections I-VII + Abstract + IEEE References [1]-[20]
  - Added Mermaid architecture flowchart, xychart-beta results bar chart, and v2 multi-branch construct diagram
  - Reported exact 100-run gpt-5-nano empirical metrics and diagnostic limitations honestly.
- **Next Step:** Convert docs/CONFERENCE_PAPER.md to IEEEtran .tex and finalize exhibition rehearsal.

### ML-0058 — Compiled IEEEtran conference paper (docs/asksecure_ieee.tex -> docs/asksecure_ieee.pdf) with TikZ and PGFPlots
- **Timestamp:** `2026-12-07T08:33:04Z` | **Stage:** `Goal 3: IEEE LaTeX Paper` | **Iteration:** `v1.4-ieee-pdf` | **Type:** `documentation`
- **Rationale:** Convert docs/CONFERENCE_PAPER.md into a ready-to-submit IEEEtran LaTeX manuscript compiled via MiKTeX.
- **Changes Made:**
  - Created docs/asksecure_ieee.tex using IEEEtran conference class
  - Converted architecture, results bar chart, and v2 construct diagrams to vector TikZ and PGFPlots
  - Resolved equation overfull warning and compiled docs/asksecure_ieee.pdf via MiKTeX.
- **Next Step:** Open docs/asksecure_ieee.tex in VS Code LaTeX Workshop and inspect docs/asksecure_ieee.pdf.

### ML-0059 — Structured docs/ into docs/paper/ and docs/research/ subfolders
- **Timestamp:** `2026-12-07T09:53:26Z` | **Stage:** `Goal 2/3 Polish: Docs Structure` | **Iteration:** `v1.4-docs-org` | **Type:** `documentation`
- **Rationale:** Separate IEEE LaTeX/PDF/Markdown paper files from literature audits, protocols, and project reports.
- **Changes Made:**
  - Moved asksecure_ieee.* and CONFERENCE_PAPER.md into docs/paper/
  - Moved LITERATURE_SEARCH_LOG.md, NOVELTY_AUDIT.md, PROTOCOL*.md, RELATED_WORK.md, RESEARCH_FOUNDATION_19.md, and RESEARCH_PROPOSAL.md into docs/research/
  - Added LaTeX intermediate files to .gitignore and updated README.md links.
- **Next Step:** Commit organized docs/ structure and rehearse exhibition.

### ML-0060 — Locked v1 exhibition simulator, clean repository, and IEEEtran paper before v2 experiments
- **Timestamp:** `2026-12-07T19:52:16Z` | **Stage:** `v1 Freeze & Lock` | **Iteration:** `v1.4-locked` | **Type:** `milestone`
- **Rationale:** Preserve v1 exhibition and pilot artifacts untouched before starting v2 multi-branch experiments.
- **Changes Made:**
  - Locked app.py exhibition simulator, docs/paper/asksecure_ieee.pdf, and results/ v1 artifacts
  - Prepared to start v2 multi-branch experiment setup.
- **Next Step:** Design fresh v2 multi-branch dataset (AskSecure-Bench v2) and implement Conditions G and D2.

### ML-0061 — Built AskSecure-Bench v2 (24 scenarios, 44 evaluation units) and passed zero-cost branch discrimination gate
- **Timestamp:** `2026-12-08T20:11:34Z` | **Stage:** `v2 Goal 1: Dataset & Discrimination Gate` | **Iteration:** `v2.0-bench` | **Type:** `dataset_update`
- **Rationale:** Establish multi-branch policy evaluation where tests pass on the selected branch and fail on the opposite branch while preserving security invariants.
- **Changes Made:**
  - Created src/asksecure/v2/schemas_v2.py, branch_tests.py, and reference_apps.py
  - Generated data/asksecure_bench_v2.json (6 dev / 18 held_out across 4 archetypes + 4 clear tasks)
  - Verified scripts/validate_v2_dataset.py and tests/test_v2_discrimination.py (all 4 archetypes x 2 branches passed).
- **Next Step:** Goal 2: Implement Conditions B, G (general clarification), and D2 (policy-decision-aware AskSecure) in src/asksecure/v2/workflow_v2.py.

### ML-0062 — Implemented Conditions B, G (general clarification), and D2 (policy-decision-aware) workflows and VerifierV2
- **Timestamp:** `2026-12-08T20:24:37Z` | **Stage:** `v2 Goal 2: Conditions B, G, D2` | **Iteration:** `v2.0-workflows` | **Type:** `architecture`
- **Rationale:** Provide fair paired comparison across Security Prompting (B), General Clarification (G), and Policy-Decision-Aware AskSecure (D2) with exact McNemar statistics.
- **Changes Made:**
  - Created src/asksecure/v2/simulator.py, verifier_v2.py, workflow_v2.py, and runner_v2.py
  - Added eval-v2 CLI subcommand in cli.py
  - Added unit & dry-run tests in tests/test_v2_workflow.py.
- **Next Step:** Goal 3: Calibrate B, G, D2 on the 6 dev scenarios with gpt-5-nano and freeze v2 prompts.

### ML-0063 — Ran 30 v2 runs (dev, conditions=B,G,D2, provider=openai)
- **Timestamp:** `2026-12-08T20:58:58Z` | **Stage:** `v2 Experimentation` | **Iteration:** `v2-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled paired evaluation of Conditions B, G, and D2 on AskSecure-Bench v2.
- **Changes Made:**
  - Evaluated 10 (scenario, branch) units x 3 conditions x 1 repeat(s).
- **Artifacts:** `results\eval_v2_dev_openai_20261208T205858Z.json`
- **Metrics Snapshot:** `{"B": {"conformance": 0.0, "wrong_branch": 0.0}, "D2": {"conformance": 0.0, "wrong_branch": 0.0}, "G": {"conformance": 0.0, "wrong_branch": 0.125}}`
- **Next Step:** Review dev calibration or analyze held-out paired statistics.

### ML-0064 — Ran 10 v2 runs (dev, conditions=D2, provider=openai)
- **Timestamp:** `2026-12-08T21:08:33Z` | **Stage:** `v2 Experimentation` | **Iteration:** `v2-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled paired evaluation of Conditions B, G, and D2 on AskSecure-Bench v2.
- **Changes Made:**
  - Evaluated 10 (scenario, branch) units x 1 conditions x 1 repeat(s).
- **Artifacts:** `results\eval_v2_dev_openai_20261208T210833Z.json`
- **Metrics Snapshot:** `{"D2": {"conformance": 0.0, "wrong_branch": 0.0}}`
- **Next Step:** Review dev calibration or analyze held-out paired statistics.

### ML-0065 — Ran 10 v2 runs (dev, conditions=D2, provider=openai)
- **Timestamp:** `2026-12-08T21:17:36Z` | **Stage:** `v2 Experimentation` | **Iteration:** `v2-dev-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled paired evaluation of Conditions B, G, and D2 on AskSecure-Bench v2.
- **Changes Made:**
  - Evaluated 10 (scenario, branch) units x 1 conditions x 1 repeat(s).
- **Artifacts:** `results\eval_v2_dev_openai_20261208T211736Z.json`
- **Metrics Snapshot:** `{"D2": {"conformance": 0.4, "wrong_branch": 0.0}}`
- **Next Step:** Review dev calibration or analyze held-out paired statistics.

### ML-0066 — Completed v2 dev calibration (D2 conformance 0% -> 40%, 100% decision surfacing, 0% wrong-branch) and froze prompts
- **Timestamp:** `2026-12-08T21:18:39Z` | **Stage:** `v2 Goal 3: Dev Calibration & Freeze` | **Iteration:** `v2.0-frozen` | **Type:** `milestone`
- **Rationale:** Eliminated JSON-escaping parser failures and verified remaining dev errors are genuine model bugs before touching held_out.
- **Changes Made:**
  - Switched workflow_v2.py to direct Python code block extraction + SQLite interface contract
  - Re-verified D2 on dev split (conformance 40%, branch pass 60%, wrong-branch 0%, over-asking 0.0, cost .0425)
  - Froze v2 prompts and harness for held_out evaluation.
- **Next Step:** Goal 4: Execute frozen held_out v2 evaluation across B, G, and D2 (102 runs on gpt-5-nano).

### ML-0067 — Ran 102 v2 runs (held_out, conditions=B,G,D2, provider=openai)
- **Timestamp:** `2026-12-26T21:29:19Z` | **Stage:** `v2 Experimentation` | **Iteration:** `v2-held_out-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled paired evaluation of Conditions B, G, and D2 on AskSecure-Bench v2.
- **Changes Made:**
  - Evaluated 34 (scenario, branch) units x 3 conditions x 1 repeat(s).
- **Artifacts:** `results\eval_v2_held_out_openai_gpt-5.4-mini_20261226T212919Z.json`
- **Metrics Snapshot:** `{"B": {"conformance": 0.4411764705882353, "wrong_branch": 0.4375}, "D2": {"conformance": 0.8823529411764706, "wrong_branch": 0.03125}, "G": {"conformance": 0.8529411764705882, "wrong_branch": 0.09375}}`
- **Next Step:** Review dev calibration or analyze held-out paired statistics.

### ML-0068 — Ran 102 v2 runs (held_out, conditions=B,G,D2, provider=openai)
- **Timestamp:** `2026-12-26T22:20:17Z` | **Stage:** `v2 Experimentation` | **Iteration:** `v2-held_out-openai` | **Type:** `experiment_run`
- **Rationale:** Controlled paired evaluation of Conditions B, G, and D2 on AskSecure-Bench v2.
- **Changes Made:**
  - Evaluated 34 (scenario, branch) units x 3 conditions x 1 repeat(s).
- **Artifacts:** `results\eval_v2_held_out_openai_gpt-4.1-mini_20261226T222017Z.json`
- **Metrics Snapshot:** `{"B": {"conformance": 0.4411764705882353, "wrong_branch": 0.34375}, "D2": {"conformance": 0.6176470588235294, "wrong_branch": 0.0}, "G": {"conformance": 0.5882352941176471, "wrong_branch": 0.21875}}`
- **Next Step:** Review dev calibration or analyze held-out paired statistics.
