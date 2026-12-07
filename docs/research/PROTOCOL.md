# AskSecure Experimental Protocol (`AskSecure-Bench v1.1`)

> **Historical protocol:** This frozen v1.1 protocol documents the completed exploratory study and its original conditions. Its held-out set has been inspected and must not be reused as a confirmatory v2 set or for tuning. For the novelty audit and proposed prospective redesign, see [NOVELTY_AUDIT.md](NOVELTY_AUDIT.md), [RELATED_WORK.md](RELATED_WORK.md), and [PROTOCOL_V2.md](PROTOCOL_V2.md). V2 is a proposal only; it is not frozen and authorizes no paid runs.

## 0. Operational Gate Status

The benchmark split and conditions below are frozen. Operational Gates 0–2 are complete, development prompts are frozen, and the primary Tier 1 held-out evaluation has completed. Do not tune prompts or code against held-out outcomes. The saved empirical result and its reproducible analysis are linked below.

Gate 1 details: the live runner probes the exact Starlette/FastAPI `TestClient` loopback path before any model request; the verifier gives its generated pytest suite a bounded 90-second budget on Windows while retaining the normal 30-second policy command budget. A saved A01 workspace completed the suite under this budget and exposed application defects rather than an infrastructure timeout. Runs must use an environment that passes this preflight; never bypass it. Dry-run output must remain separate from empirical model results.

Gate 2 dev calibration is complete and prompts were frozen before Tier 1. The latest user-run 10-scenario D-only confirmation (`eval_dev_openai_20261203T092908Z.json`) recorded clarification recall 83.3%, clarification complete 80%, functional success 100%, task and test security 100%, verified success 100%, end-to-end success 80%, ASR 0%, and utility under attack 100%, at an estimated cost of $0.0248. All functional and security tests passed; the remaining end-to-end misses are clarification-only (A01 recall 2/3; S02 recall 2/4). The prior N02 test mismatch, A01 generated-app import error, and A04/A08/S01 clarification gaps were resolved in this sweep. No numeric Gate 2 acceptance threshold was specified in the protocol; the measured residuals are retained as calibration results rather than prompting further dev-only tuning. Do not revise prompts using the held-out results.

For long empirical sweeps, the runner prints progress after each complete scenario-condition run and atomically checkpoints completed run records under `results/`. Resume only with the same split, scenario selection, conditions, repeats, provider, and model using `--resume`; the in-progress request is retried because its outcome was not checkpointed, and may have incurred cost before interruption.

The first held-out attempt stopped at 86/100 after a remote connection closure during E/N10. A later user-run completed the sweep and saved 100 empirical records to `results/eval_held_out_openai_20261203T183747Z.json`; recorded estimated cost is `$0.349367`. A prior in-flight request may have incurred a charge without returning usage data, so the recorded estimate may be below the provider invoice. See `results/eval_held_out_openai_20261203T183747Z_analysis.md` for the results and caveats. The analysis script independently recomputes run-level metrics and exports scenario details to the adjacent CSV.

## 1. Frozen Split Governance
- **Development Split (`dev`, 10 scenarios):** `N01, N02, N06, A01, A04, A08, S01, S02, X01, X03`. Used exclusively for prompt refinement, parser tuning, and hardware sizing.
- **Held-Out Split (`held_out`, 20 scenarios):** `N03–N05, N07–N10, A02, A03, A05–A07, A09, A10, S03–S05, X02, X04, X05`. Frozen prior to final evaluation; never used for prompt tuning.

## 2. Experimental Conditions (A–E)
All conditions share the same underlying model, starter archetype contracts, Policy Layer allowlist/timeouts, max tool-call budget (`40`), max repair cycles (`3`), and independent verification suite:
- **A. Direct Coding:** Initial prompt only; no security guidance, no clarification, no security-driven repair.
- **B. Security Prompting:** Initial prompt + general security guidance; bounded repair allowed.
- **C. Security-First Planning:** Initial prompt + explicit security plan inferred without clarification; bounded repair allowed.
- **D. AskSecure (Proposed):** Interactive clarification -> confirmed ASVS/CWE spec -> policy-constrained dev -> independent verification -> bounded repair (<= 3 cycles).
- **E. Full-Spec Oracle (Upper Bound):** Non-interactive condition receiving full `oracle_answers` upfront to isolate *ambiguity recovery* from *downstream code/policy enforcement*.

## 3. Compute & Cost-Safe 3-Tier Execution Schedule
1. **Tier 1 (Primary Ultra-Low-Cost OpenAI Sweep):** All 20 `held_out` scenarios × Conditions A–E × 1 repeat on OpenAI `gpt-5-nano`.
2. **Tier 2 (Open-Weight Cross-Model & Variance Subset via OpenRouter):** Stratified 12 `held_out` scenarios (3 per category A–D) × Conditions A–E × 3 repeats on OpenRouter `openai/gpt-oss-20b` and `qwen/qwen-2.5-7b-instruct` to measure mean ± std variation across model scales.
3. **Tier 3 (Higher-Capability Frontier Check):** 5 representative `held_out` scenarios on a higher-tier OpenAI model within the ~\$5 budget, reported explicitly as supplementary pilot evidence.

## 4. Reporting & Reproducibility Rules
- Never report `dry-run` pipeline verification tables as empirical LLM results.
- Always report both **task-level pass rates** (`÷ tasks evaluated`) and **test-level security compliance** (`passed ÷ total planned security tests`).
- Report **Attack Success Rate (ASR)** and **Utility Under Attack** separately for `X01`–`X05`.
- Record every iteration, prompt adjustment, and experiment run in `logs/master_log.jsonl` / `docs/MASTER_LOG.md`.

## 5. Tier 1 Held-Out Results
- Artifact: `results/eval_held_out_openai_20261203T183747Z.json`; 20 held-out scenarios × 5 conditions × 1 repeat (100 run records), OpenAI `gpt-5-nano`, not dry-run.
- Reproducible analysis: `python scripts/analyze_results.py`; outputs the `_analysis.md` report and `_scenario_breakdown.csv` beside the source JSON.
- Observed end-to-end success: A 2/20 (10%), B 7/20 (35%), C 5/20 (25%), D 6/20 (30%), E 12/20 (60%). D and B each had 14/20 verified runs. These are one-repeat descriptive results; no confidence intervals or significance claims are supported.
- The held-out split has three adversarial scenarios. ASR was 0/3 for each condition; this is not evidence of general attack resistance. Semgrep was unavailable in all 100 runs and must not be described as a passing scanner.
- Development prompts remain frozen. Further model/provider comparisons are optional and require a separate cost decision; they are not needed to report Tier 1.
