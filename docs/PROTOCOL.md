# AskSecure Experimental Protocol (`AskSecure-Bench v1.1`)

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
