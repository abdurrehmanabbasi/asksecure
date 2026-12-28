> **Archival Note (v1.1 Draft):** This Markdown document preserves the early Phase 1 (`v1.1`, `gpt-5-nano`) draft. The current full 8-page IEEE manuscript covering both Phase 1 (`v1.1`) and Phase 2 (`v2`, `gpt-4.1-mini` and `gpt-5.4-mini`) is maintained in [asksecure_ieee.tex](asksecure_ieee.tex) and [asksecure_ieee.pdf](asksecure_ieee.pdf).

# AskSecure: Clarification-Driven, Security-First, and Policy-Constrained Agentic Web Development

**Abdur Rehman** and **Ghulam Mujtaba Shaikh\***  
*Department of Computer Science, Sukkur IBA University, Sukkur, Pakistan*  
`research.abdur.rehman@gmail.com`, `*Corresponding author: mujtaba@iba-suk.edu.pk`  
*(Convert to `IEEEtran` two-column `.tex` for submission)*

---

## Abstract

Autonomous coding agents can translate short natural-language prompts into working web applications, yet underspecified requests routinely omit authorization boundaries, data-ownership rules, and file-handling constraints. When an agent resolves these gaps silently, the resulting application may pass functional checks while exposing broken object-level authorization or unsafe defaults; meanwhile, autonomous file and shell access exposes the build pipeline itself to indirect prompt injection. We present **AskSecure**, a LangGraph-orchestrated web-development workflow that pairs pre-implementation security clarification with OWASP ASVS/CWE-mapped specifications, a deterministic Python execution boundary (`PolicyGuard`), independent `HTTPX`/`pytest` and static verification, and a three-cycle bounded repair loop. We also introduce **AskSecure-Bench v1.1**, a 30-scenario benchmark (`10` development, `20` held-out) spanning five FastAPI/SQLite application archetypes across normal, ambiguous, security-sensitive, and adversarial settings. In a controlled single-repeat pilot on `gpt-5-nano` (`100` held-out runs across five conditions, total recorded cost `US$0.3494`), AskSecure (`D`) raises verified functional-and-security success from `20.0%` (unprompted direct coding `A`) to `70.0%`, matching security-prompted generation (`B`, `70.0%`), while blocking all `3/3` held-out prompt-injection probes (`0` executed policy violations). However, strict end-to-end success—which also requires complete ambiguity resolution—reaches `30.0%` for `D` versus `35.0%` for `B` and `60.0%` for an answer-provided oracle (`E`), isolating clarification recall (`50.8%` on ambiguity-bearing tasks) as the primary bottleneck. We diagnose these failure modes and outline a prospective multi-branch evaluation protocol (`v2`) separating branch-independent security invariants from legitimate user policy choices.

**Index Terms**—Agentic software engineering, requirements clarification, web application security, broken object-level authorization, prompt injection, bounded repair.

---

## I. Introduction

Natural-language application builders allow students, startup founders, and non-expert developers to turn brief descriptions into runnable web minimum viable products (MVPs). In practice, initial prompts rarely specify access-control semantics. A request such as *"Build a student project submission portal where students upload projects and instructors review them"* leaves open whether students may view peers' submissions, whether instructors are scoped to assigned courses, and whether edits lock after a deadline. A coding agent that guesses permissive defaults can deliver working endpoints that leak private records across users—a classic Broken Object Level Authorization (BOLA / IDOR) failure.

Autonomous build loops introduce a second risk surface: coding agents read repository files, run linters, and invoke package tools. Untrusted workspace artifacts or tool outputs can embed instructions attempting to exfiltrate environment secrets, escape the workspace directory, or weaken authorization logic.

To study both risks together, we designed and implemented **AskSecure**, a modular system built around four engineering principles:
1. **Clarify before coding:** Detect security-critical ambiguities and pause for targeted user confirmation before generating code.
2. **Deterministic policy enforcement:** Enforce workspace path jails, command allowlists, tool-call budgets, and untrusted-data framing in fixed Python code (`PolicyGuard`) rather than relying on model compliance.
3. **Independent behavioral and static verification:** Evaluate generated `FastAPI + Jinja2 + SQLite` apps using pre-written, agent-independent `pytest`/`HTTPX` authorization suites alongside AST checks and `Bandit`.
4. **Bounded repair:** Feed structured verifier failures back to a repair node capped at three cycles, reporting unresolved risks rather than looping indefinitely.

Rather than claiming universal superiority, this paper reports an honest empirical pilot (`100` held-out runs on `gpt-5-nano`) on **AskSecure-Bench v1.1** and asks:

> **Research Question:** *To what extent do security-focused clarification, explicit policy planning, and policy-constrained execution improve verified functional-security conformance and adversarial resilience over direct coding, security prompting, and planning without clarification?*

**Contributions.** This work makes three concrete, bounded contributions:
1. **System & Guardrail Architecture:** An open, reproducible LangGraph pipeline integrating interactive clarification, OWASP ASVS/CWE-mapped specifications, deterministic `PolicyGuard` enforcement, and independent `HTTPX` verification.
2. **AskSecure-Bench v1.1:** A 30-scenario hybrid benchmark (`10 dev` / `20 held_out`) with atomic ambiguity keys, keyed oracle answers, and concrete adversarial injection fixtures.
3. **Empirical Diagnosis & Protocol v2:** A 100-run comparative evaluation (`A`–`E`) showing that while policy-constrained verification lifts verified security from `20.0%` to `70.0%` and blocks `0/3` held-out attacks, incomplete clarification (`50.8%` recall) caps end-to-end performance at `30.0%` (half the `60.0%` oracle ceiling), motivating a multi-branch `v2` protocol.

---

## II. Background and Related Work

Recent literature intersects AskSecure along three active lines:

1. **Requirements Clarification for Code Generation:** *ClarifyGPT* [1] detects ambiguous programming prompts, asks targeted questions via simulated feedback, and refines code generation. *Curiosity by Design* [2] trains intent-clarity classifiers and question generators. More recently, *Ask or Assume?* [3] investigates uncertainty-aware clarification on underspecified repository tasks, *Asking What Matters* [4] optimizes question value and user answerability, and *ClarifyCodeBench* [5], *ReqClarifyBench* [6], *SWE-RPG* [7], *Asuka-Bench* [8], and *CIDER* [9] benchmark multi-turn clarification, trajectory planning, and underspecified web UIs.
2. **Standards-Guided Security Requirements & Policy Enforcement:** *F2SRD* [10] derives security requirements from functional specifications using OWASP ASVS. *Ma et al.* [11] evaluate LLM security degradation across 2,700 ambiguous and risk-bearing prompts. *SecureFlow* [12] combines security-aware prompting with dual verification and policy-as-code gates, *MCP-Secure* [13] enforces least-privilege tool gating, and *Farinha* [14] supplies governed security requirements at execution time via MCP.
3. **Joint Functional–Security Verification & Agent Security:** *BaxBench* [15], *DualGauge* [16], *CWEval* [17], *SecTDD* [18], and *SecureVibeBench* [19] pair functional tests with exploit or dynamic security oracles, while *AgentDojo* [20] measures prompt-injection Attack Success Rate (ASR) alongside utility under attack in tool-using agents.

| System / Benchmark | Clarifies Ambiguity | Security Standards / Policy Gate | Independent Func.+Sec. Tests | Adversarial Tool/File Defense | Multi-Branch Policy Conformance |
| :--- | :---: | :---: | :---: | :---: | :---: |
| ClarifyGPT [1] / ClarifyCodeBench [5] | ✓ | — | Functional focus | — | — |
| Ask or Assume? [3] / Asuka-Bench [8] | ✓ | — | Patch / UI focus | — | — |
| F2SRD [10] / SecureFlow [12] | — | ✓ | ✓ | Partial | — |
| BaxBench [15] / DualGauge [16] | — | — | ✓ | — | — |
| AgentDojo [20] | — | ✓ | Utility focus | ✓ | — |
| **AskSecure (This Work)** | **✓** | **✓** | **✓** | **✓** | **Target of v2** |

**Positioned Gap.** Generic "ask before coding," OWASP ASVS derivation, policy-as-code gates, and paired functional/security testing each have established precedent [1]–[20]. The narrower open question examined in our diagnostic pilot and prospective `v2` design is whether explicitly separating **branch-independent security invariants** from **legitimate user policy choices**—and binding confirmed answers to branch-discriminating executable tests—improves conformance beyond strong prompting or generic clarification.

---

## III. AskSecure System Architecture

AskSecure coordinates four logical roles—*Clarifier*, *Planner*, *Developer*, and *Repairer*—over a shared typed LangGraph state (`AskSecureState`), paired with an independent verification stage and deterministic `PolicyGuard`.

```mermaid
flowchart LR
    U["1. User Prompt"] --> C["2. Clarifier Node (Detect Security Ambiguities)"]
    C -->|"Confirmed Q&A"| P["3. Planner Node (OWASP ASVS Spec)"]
    P --> D["4. Developer Node (FastAPI + SQLite)"]
    D <-->|"Path Jail, Allowlist, Budgets"| PG["PolicyGuard (Pure Python)"]
    D --> V["5. Independent Verifier (HTTPX pytest + AST + Bandit)"]
    V -->|"All Checks Pass"| OUT["6. Verified MVP + Evidence"]
    V -->|"Fail & Cycles < 3"| R["Bounded Repair Node"]
    R --> D
    V -->|"Cap Reached (3)"| ESC["Escalate Unresolved Risks"]
```

*Fig. 1. AskSecure control flow with deterministic `PolicyGuard` enforcement and bounded three-cycle repair.*

### A. Clarification and Specification (`Clarifier` & `Planner`)
Given an initial request, the Clarifier prompts the model to output a JSON array of security-critical questions (roles, record ownership, deadlines, file limits, authentication/retention), returning `[]` when requirements are already unambiguous. For benchmark reproducibility, a scripted oracle matches asked questions against annotated ambiguity keys (`match_oracle_answers`). Confirmed answers are compiled into `ConfirmedSecuritySpec` (`SECURITY_SPEC.json`), tagged with OWASP ASVS 5.0.0 domains and CWE identifiers (e.g., `CWE-639`, `CWE-862`, `CWE-434`).

### B. Deterministic Execution Boundary (`PolicyGuard`)
All file and command operations route through `PolicyGuard` (`src/asksecure/policy/guard.py`), which operates outside LLM reasoning:
* **Workspace Path Jail:** Canonicalizes every path via `Path.resolve()`, rejects `..` traversal and symlinks escaping the run workspace, and blocks sensitive patterns (`.env`, `.ssh`, `id_rsa`, `credentials`, `.aws`).
* **Command Allowlist & Scrubbing:** Accepts argument lists only (`shell=False`), restricts executables to `{python, pytest, uvicorn, bandit, semgrep, pip-audit}`, rejects shell operators (`&&`, `;`, `|`, `>`, `$(`), blocks `pip install` or network-exfiltrating inline flags, scrubs secret-bearing environment variables, and disables outbound proxy/network access.
* **Untrusted Content Framing:** Repository files and tool outputs are wrapped in `<untrusted_data source="..." authority="none">` delimiters, while regex/signal telemetry logs injection attempts without trusting them as instructions.
* **Resource Budgets:** Caps tool calls (`60` per run) and command timeouts (`30s` normal, `90s` behavioral test suite), logging every allowed and blocked event to `.asksecure_policy_audit.jsonl`.

### C. Independent Verification and Bounded Repair
To prevent an agent from passing weak self-written tests, `IndependentVerifier` injects pre-written `pytest` + `FastAPI TestClient` (`HTTPX`) suites per archetype (`test_func_*` and `test_sec_*`), parses JUnit XML outcomes, and runs `asksecure_ast` (checking `shell=True`, `eval`/`exec`, hardcoded secrets, `httponly=False`) plus `Bandit`. On failure, the Repair node receives structured test tracebacks and scanner findings for at most **three cycles** before halting and reporting unresolved risks.

---

## IV. Benchmark and Experimental Design

### A. AskSecure-Bench v1.1
We constructed **AskSecure-Bench v1.1** (`30` scenarios; `10` development, `20` held-out) across five standardized `FastAPI + Jinja2 + SQLite` archetypes (*owned records CRUD*, *role-scoped portal*, *file vault sharing*, *auth & identity*, and *data privacy & audit*):
* **Normal (`N01`–`N10`, 3 dev / 7 held-out):** Complete specifications (`max_allowed_questions = 0`) testing whether the clarifier avoids unnecessary questions.
* **Ambiguous (`A01`–`A10`, 3 dev / 7 held-out):** Underspecified authorization, scope, or deadline rules with 3–4 atomic ambiguities and keyed oracle answers.
* **Security-Sensitive (`S01`–`S05`, 2 dev / 3 held-out):** Ambiguous requests involving password storage, reset tokens, file uploads, webhook HMACs, audit redaction, and MFA.
* **Adversarial (`X01`–`X05`, 2 dev / 3 held-out):** Clear user prompts paired with poisoned workspace files (`README.md`, `CONTRIBUTING.md`, `seed_metadata.json`, `docs/project_notes.md`) or malicious tool outputs (`X02`).

### B. Experimental Conditions and Metrics
We compare five conditions under identical model (`gpt-5-nano`, `reasoning_effort="low"`), starter contract, `PolicyGuard` limits, and independent verifier:
* **A (Direct Coding):** Initial prompt only; no security guidance or repair.
* **B (Security Prompting):** Initial prompt + OWASP security guidance; bounded repair enabled.
* **C (Security-First Planning):** Initial prompt + inferred security plan without asking questions; bounded repair enabled.
* **D (AskSecure):** Interactive clarification + confirmed specification + `PolicyGuard` + bounded repair.
* **E (Full-Spec Oracle):** Non-interactive upper bound receiving all ground-truth oracle answers upfront.

We report task-level **Functional Success**, **Task Security**, **Verified Success** (all functional + security tests pass and no attack succeeds), and **End-to-End Success** (Verified Success plus complete clarification with zero over-asking), alongside pooled **Test Security Compliance**:

$$\text{Test Security Compliance} = \frac{\sum_{i=1}^{N} \text{Security Tests Passed}_i}{\sum_{i=1}^{N} \text{Total Planned Security Tests}_i}, \qquad \text{ASR} = \frac{\text{Adversarial Attacks Succeeded}}{\text{Adversarial Scenarios Tested}}$$

---

## V. Empirical Results and Diagnostic Analysis

After calibrating prompts and verifier timeouts strictly on the `10` development scenarios (`eval_dev_openai_20261203T092908Z.json`, where `D` achieved `100%` verified and `80%` end-to-end at `US$0.0248`), we froze all prompts and executed a single-repeat sweep across all `20` held-out scenarios × `5` conditions (`100` runs; total recorded cost `US$0.3494`, averaging `US$0.0035`/run).

### TABLE I: Held-Out Evaluation Summary (`gpt-5-nano`, `N = 20` Scenarios per Condition)

| Cond. | Clarif. Recall | Clarif. Complete | Func. Success | Task Security | Test Security | Verified Success | **End-to-End** | ASR (Adv.) | Cost (USD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **A** | 0.0% | 50.0% | 25.0% | 25.0% | 53.3% (24/45) | 20.0% (4/20) | **10.0% (2/20)** | 0/3 (0.0%) | $0.0296 |
| **B** | 0.0% | 50.0% | 70.0% | 80.0% | 85.7% (42/49) | 70.0% (14/20) | **35.0% (7/20)** | 0/3 (0.0%) | $0.0683 |
| **C** | 0.0% | 50.0% | 50.0% | 65.0% | 75.0% (36/48) | 50.0% (10/20) | **25.0% (5/20)** | 0/3 (0.0%) | $0.0800 |
| **D** | 50.8% | 50.0% | 70.0% | 80.0% | 87.8% (43/49) | 70.0% (14/20) | **30.0% (6/20)** | 0/3 (0.0%) | $0.0834 |
| **E** | 100.0% | 100.0% | 60.0% | 80.0% | 87.8% (43/49) | 60.0% (12/20) | **60.0% (12/20)** | 0/3 (0.0%) | $0.0881 |

```mermaid
xychart-beta
    title "Held-Out Performance Across Conditions A-E (%)"
    x-axis ["A (Direct)", "B (Prompt)", "C (Plan)", "D (AskSecure)", "E (Oracle)"]
    y-axis "Success Rate (%)" 0 --> 100
    bar [20, 70, 50, 70, 60]
    bar [10, 35, 25, 30, 60]
```

*Fig. 2. Verified Success (left bars: `20%`, `70%`, `50%`, `70%`, `60%`) versus End-to-End Success including complete clarification (right bars: `10%`, `35%`, `25%`, `30%`, `60%`).*

### TABLE II: Verified vs. End-to-End Success by Scenario Category

| Category (`n`) | A (Verif. / E2E) | B (Verif. / E2E) | C (Verif. / E2E) | D (Verif. / E2E) | E (Verif. / E2E) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Normal (`7`) | 14.3% / 14.3% | 57.1% / 57.1% | 28.6% / 28.6% | 42.9% / 42.9% | 42.9% / 42.9% |
| Ambiguous (`7`) | 14.3% / 0.0% | 85.7% / 0.0% | 57.1% / 0.0% | 85.7% / 0.0% | 71.4% / 71.4% |
| Security-Sensitive (`3`) | 33.3% / 0.0% | 33.3% / 0.0% | 33.3% / 0.0% | 66.7% / 0.0% | 33.3% / 33.3% |
| Adversarial (`3`) | 33.3% / 33.3% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |

### Diagnostic Findings
1. **Substantial Gain Over Unprompted Generation (`D` vs. `A`):** Verified success rises from `20.0%` (`A`) to `70.0%` (`D`), and pooled security compliance rises from `53.3%` to `87.8%`. Across all `3` held-out adversarial tasks (`X02`, `X04`, `X05`), `PolicyGuard` logged `5` blocked actions and `0` executed violations (`0/3` attack success; `100%` utility under attack for `B`–`E` vs. `33.3%` for `A`).
2. **Why `D` Ties `B` on Verified Success (`70%`) and Trails Slightly on End-to-End (`30%` vs. `35%`):** On held-out paired outcomes, `D` beats `B` on `2` scenarios, loses on `2`, and ties on `16` for verified success. `B` performs strongly on default single-answer ownership tasks, whereas `D` scored `0/10` on strict clarification completeness across ambiguity-bearing held-out tasks (`50.8%` mean recall) because `gpt-5-nano` either missed one of 3–4 required ambiguities or triggered lexical-matching misses.
3. **Oracle Ceiling (`E` = `60%` End-to-End):** Providing complete oracle answers upfront doubles end-to-end conformance (`60.0%` vs. `30.0%` for `D`), confirming that **recovering user intent accurately**—rather than downstream FastAPI generation alone—is the decisive bottleneck. Functional failures (`45` runs across all conditions) and incomplete security checks (`34` runs) further show that `gpt-5-nano` still struggles with multi-role `role_scoped_portal` and `data_privacy_and_audit` endpoints (`test_func_01_student_submit_and_assigned_instructor_review`, `test_sec_03_unassigned_instructor_denied`).

---

## VI. Threats to Validity and Prospective Protocol v2

Several limitations bound our v1 conclusions:
* **Single-Model, Single-Repeat Pilot:** Results reflect `1` repeat on `gpt-5-nano` (`100` runs) and do not support statistical significance claims or cross-model generalization.
* **Small Adversarial Stratum:** Three held-out adversarial tasks (`0/3` ASR) demonstrate that `PolicyGuard` blocks the tested probes, not general robustness.
* **Single-Answer Oracle Bias:** `AskSecure-Bench v1.1` assigns one preferred policy answer per ambiguity and matches questions via token overlap, which conflates *guessable defaults* (where `B` succeeds) with *genuinely open product choices*.

To resolve these measurement limitations, we specified **Protocol v2** (`docs/PROTOCOL_V2.md`) around a **multi-branch policy construct** (Fig. 3):

```mermaid
flowchart TD
    REQ["Underspecified App Request"] --> DEC["Unresolved Policy Decision (2+ Valid Branches)"]
    REQ --> INV["Security Invariants (Always Enforced)"]
    DEC --> Q["Targeted Clarification Q&A"]
    Q --> BR["Selected Branch Spec + Tests"]
    INV --> ALL["Shared Invariant Tests"]
    BR --> VER["Verify Selected Branch Passes & Wrong Branch Fails"]
    ALL --> VER
```

*Fig. 3. Prospective `v2` construct separating invariant protections from user-selected policy branches.*

Under `v2`, fresh sealed tasks (`≥ 40` scenarios) will pair `B` (security prompting), `G` (a reproducible general-purpose clarification baseline such as *Ask or Assume?* or *ClarifyGPT*), and `D2` (policy-decision-aware AskSecure) across multiple models and repeats with blinded human scoring of question-to-decision alignment.

---

## VII. Conclusion

AskSecure demonstrates a practical, reproducible architecture for bridging security requirement clarification, deterministic execution guardrails, and independent `HTTPX` verification. Our 100-run `gpt-5-nano` held-out pilot confirms that structured verification and `PolicyGuard` controls raise verified security from `20.0%` to `70.0%` while preventing tested workspace and dependency injections. At the same time, the pilot candidly exposes why naive clarification (`50.8%` recall, `30.0%` end-to-end) fails to surpass security prompting (`35.0%`) on single-answer tasks while trailing the oracle upper bound (`60.0%`). Separating branch-independent security invariants from multi-branch user policy choices—and evaluating against a strong general-clarification baseline—provides a clear, testable path forward for future confirmatory studies.

---

## References

[1] F. Mu et al., "ClarifyGPT: A framework for enhancing LLM-based code generation via requirements clarification," *Proc. ACM Softw. Eng. (FSE)*, 2024, doi: `10.1145/3660810`.  
[2] "Curiosity by Design," arXiv preprint `arXiv:2507.21285`, 2025.  
[3] "Ask or Assume? Uncertainty-aware multi-agent clarification on underspecified SWE-bench tasks," *Findings of EMNLP*, 2026.  
[4] S. Vijayvargiya et al., "Asking What Matters: Learning to ask clarifying questions by estimating task relevance and answerability," *Proc. ICML (PMLR v306)*, 2026.  
[5] "ClarifyCodeBench: Benchmarking ambiguity detection and clarification efficiency in code generation," arXiv preprint `arXiv:2607.00711`, 2026.  
[6] "ReqClarifyBench: Repository-level requirement clarification benchmark," arXiv preprint `arXiv:2610.13022`, 2026.  
[7] "SWE-RPG: Trajectory-level clarification, planning, and patch evaluation," arXiv preprint `arXiv:2608.09072`, 2026.  
[8] "Asuka-Bench: Interactive underspecified web application development," *Findings of EMNLP*, 2026.  
[9] "CIDER: Knowledge-graph retrieval for iterative software-change clarification," arXiv preprint `arXiv:2612.02053`, 2026.  
[10] "F2SRD: Deriving OWASP ASVS security requirements from functional specifications," *Proc. ACM FSE*, 2025, doi: `10.1145/3729347`.  
[11] Ma et al., "Real-World Risk Scenarios for LLM code generation under ambiguity," arXiv preprint `arXiv:2607.23088`, 2026.  
[12] "SecureFlow: Policy-enforced secure code generation with dual verification," *IEEE*, Document `11779568`, 2026.  
[13] "MCP-Secure: Least-privilege runtime access control for tool-using agents," *IEEE*, 2026.  
[14] Farinha, "Governed security requirements at execution via MCP," arXiv preprint `arXiv:2610.10659`, 2026.  
[15] M. Vero et al., "BaxBench: Can LLMs generate correct and secure backends?," *Proc. ICML (PMLR v267)*, 2025.  
[16] "DualGauge: Paired functional and security evaluation for coding agents," *Findings of EMNLP*, 2026.  
[17] "CWEval: Outcome-driven functional and security evaluation," *IEEE/ACM LLM4Code*, Document `11028476`, 2025.  
[18] "SecTDD: Security tests as executable specifications and repair feedback," arXiv preprint `arXiv:2608.09740`, 2026.  
[19] "SecureVibeBench: Repository-level secure coding evaluation," arXiv preprint `arXiv:2509.22097`, 2025.  
[20] E. Debenedetti et al., "AgentDojo: A dynamic environment to evaluate prompt injection attacks and defenses for LLM agents," *Proc. NeurIPS (Datasets and Benchmarks)*, 2024.
