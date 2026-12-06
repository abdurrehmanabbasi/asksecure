# Research Proposal: Clarification for Secure Software with Legitimate Policy Choices

**Version:** 1.0  
**Status:** Proposal for review; not preregistered, dataset not frozen, and no model runs authorized.  
**Scope:** The related-work evidence is limited to the 19 records already screened in [RESEARCH_FOUNDATION_19.md](RESEARCH_FOUNDATION_19.md). No additional literature is used here.  
**Relationship to prior work:** This proposal extends the prospective design in [PROTOCOL_V2.md](PROTOCOL_V2.md) into a complete research plan. It does not change the v1 benchmark, its scores, or its frozen prompts.

## 1. Proposed Title

**From Clarification to Policy-Conformant Secure Code: Evaluating User-Selected Security Policies, Invariant Controls, and Executable Tests in Coding Agents**

## 2. Abstract

Coding agents often receive requests that leave a security-relevant product decision unresolved. Some unresolved decisions have several legitimate answers, such as whether a manager may view records for their own team or the whole organization. Other requirements are security invariants and must hold whichever answer the user selects, such as preventing access across tenant boundaries. A system that guesses the policy may produce working code that implements the wrong product; a system that asks a question may still misunderstand the answer or fail to implement it.

This proposal studies whether an explicit security-policy decision record, separated from invariant security requirements and linked to branch-specific executable tests, improves secure functional conformance over general-purpose clarification and security prompting. The candidate research gap is derived only from the project’s fixed set of 19 screened works. That set establishes prior research on code clarification, underspecification, security requirements, secure code generation, and combined functional/security testing. It does not establish a settled novelty or priority claim for the proposed intersection. The closest records and incomplete full-text/database coverage remain material limitations.

The study will use a fresh, independently reviewed task set containing clear requests and requests with multiple legitimate policy branches. All conditions will receive paired task-and-answer instances under equal model, tool, question, repair, and verification budgets. The primary outcome will be task-level selected-branch secure functional conformance: all core functional tests, assigned-branch tests, and shared invariant security tests must pass. The main contrast will compare the policy-aware method (D2) with a reproducible general clarification baseline (G). Security prompting without clarification (B) is a secondary comparator. Human raters will assess decision coverage and answer interpretation; executable tests will assess behavior. Sample size and repeats will be selected by paired power or precision analysis before any confirmatory run. Runs will be staged behind dataset, measurement, cost, and preregistration gates. No paid run is authorized by this proposal.

## 3. Background and Evidence from the Fixed 19 Records

The fixed 19 records fall into three connected research lines:

1. **Clarification and requirements discovery (records 1–10):** ClarifyGPT, Curiosity by Design, Ask or Assume?, Asking What Matters, ClarifyCodeBench, ReqClarifyBench, SWE-RPG, Asuka-Bench, CIDER, and What Prompts Don’t Say establish that ambiguity detection, asking, user feedback, answerability/relevance, clarification benchmarks, and downstream code outcomes are active research topics. Generic “ask before coding” or question ranking alone is not a defensible contribution.
2. **Security requirements and secure generation (records 11, 13, 17, 19):** F2SRD, Ma et al., SecureFlow, and Farinha cover standards-derived security requirements, security-relevant risk scenarios, security-aware/policy-enforced workflows, or governed requirements supplied to agents. Security reminders, standards mapping, and policy gates alone are not new claims for this project.
3. **Executable function and security evaluation (records 12, 14–16, 18):** BaxBench, DualGauge, CWEval, SecTDD, and SecureVibeBench establish functional and security testing, exploits, scanners, and test-guided generation as evaluation approaches. Joint function/security verification alone is not novel.

The candidate intersection is narrower: **multiple legitimate user-selected policy branches, security invariants that must hold across every branch, and branch-specific executable tests that determine whether the generated result implements the assigned answer.** Within the reviewed set, the synthesis did not identify a study centered on that full intersection. This is a provisional gap statement, not proof that no such work exists. CIDER is a close challenge because it grounds iterative clarification in project knowledge and handles security-adjacent constraints. Ma et al. study ambiguity and security risks; SecureFlow and Farinha study security-aware or governed requirements; the testing benchmarks establish strong adjacent evaluation methods. A full-text and citation review could narrow or invalidate the gap.

The complete fixed-set paper-by-paper evidence, scope boundaries, and links are in [RESEARCH_FOUNDATION_19.md](RESEARCH_FOUNDATION_19.md). This proposal uses only those records and makes no broader claim about the entire field.

## 4. Problem Statement and Candidate Contribution

The project’s current v1 benchmark commonly evaluates a task against a single annotated answer or expected clarification. That setup does not adequately represent cases where more than one policy is legitimate. It can penalize an agent for choosing a permissible policy, or reward a safe restrictive default even when the user explicitly selected a different valid behavior. It also does not provide a robust test of whether the agent preserves security requirements while implementing the chosen branch.

The proposed system represents three linked but distinct things:

- **Invariant requirement:** must remain true under every branch.
- **Policy decision:** an unresolved product choice with two or more valid answers.
- **Selected branch contract:** the behavior and tests required after the user answers.

The proposed contribution is an **evaluation construct and method**, not a claim that a particular prompt or agent architecture is already superior. It combines a decision record, invariant/choice separation, answer-to-test traceability, and branch-discriminating tests. Its value will depend on whether the gap survives completion of the fixed-set review and whether a controlled study demonstrates a measurable advantage.

### Illustrative task (new-study example only)

Initial request: “Build a dashboard for managers to view staff records.” Legitimate answers might allow managers to see only their own team or all teams in their organization. An invariant might require every user to be authenticated and prevent one organization from accessing another organization’s records. After a simulated user selects “own team,” the selected-branch tests check own-team access and deny other-team access; shared invariant tests check tenant isolation under both branch definitions. The system must not ask whether the invariant may be removed. This is an illustration of the proposed task format, not an existing v2 task or a result.

## 5. Research Objectives, Questions, and Hypotheses

### Objectives

1. Define and validate task annotations for policy choices, invariant controls, branch-specific behavior, and abstention/default behavior.
2. Implement a policy-aware clarification condition whose decision record links a user answer to a concrete branch contract and executable tests.
3. Compare that method with general-purpose clarification and security prompting under equal budgets.
4. Measure behavioral conformance, question quality, cost, latency, and invariant security separately.

### Research questions

- **RQ1:** Does the policy-aware method improve selected-branch secure functional conformance over a strong general-purpose clarification baseline?
- **RQ2:** Does it improve that outcome over security prompting without clarification?
- **RQ3:** Does it increase policy-decision coverage and correct answer interpretation without increasing unnecessary questions on clear tasks?
- **RQ4:** Does the method preserve shared invariant controls across legitimate policy branches, at comparable execution and question budgets?
- **RQ5 (cost):** What additional model calls, tokens, time, and estimated spend are associated with any observed improvement?

### Hypotheses and guardrail

- **H1 (primary):** D2 has a higher selected-branch secure functional conformance rate than G.
- **H2 (secondary):** D2 has a higher primary outcome than B.
- **H3 (secondary):** D2 improves decision coverage on policy-bearing tasks without increasing unnecessary questions on clear tasks, compared with G.
- **Safety guardrail:** D2 must not reduce invariant-test pass rate versus B beyond a non-inferiority margin set by independent security reviewers before outcomes are observed.

The practical-effect threshold, non-inferiority margin, and exact inferential model are not yet selected. They must be justified and frozen with domain and statistical review before the confirmatory run.

## 6. Methodology

### 6.1 Study design

Use a controlled, paired comparison. Each experimental unit is a **task × assigned policy answer branch**. All conditions receive the same task/branch units, and run order is randomized. For policy-bearing tasks, sample a balanced set of legitimate branches. The complete test suite for a task must validate every branch, even if the generation run is assigned one branch. Clear tasks, for which clarification is not needed, are included to measure over-asking.

The study is a benchmark experiment with a controlled simulated user, not a human-user study. The simulator will return a fixed, logged answer when the agent asks a semantically relevant question. It will not disclose hidden answer keys or reward unrelated questions. Any future study with people requires a separate protocol and applicable ethics review.

### 6.2 Dataset construction and annotation

Create a **fresh v2 task set**. Do not reuse inspected v1 held-out tasks for tuning or confirmation. Begin with at least 40 candidate tasks, across at least four application archetypes and several prespecified decision families: ownership/tenant boundaries, role scope, delegation/approval, and data lifecycle. Include both clear tasks and tasks with multiple valid policy answers. Forty is a starting target, not a justified final sample size; final task and repeat counts come from a paired power/precision analysis.

For each task, record:

- Initial request and task context.
- Whether clarification is warranted and why.
- Decision identifier, two or more legitimate answers, and answer-specific behavior.
- Safe default/abstention behavior if no answer is obtained.
- Invariants applying to every branch and their rationale.
- Expected question concepts, rather than one exact wording.
- Core functional acceptance criteria.
- Branch-specific tests and shared invariant security tests.
- Trace from assigned answer to structured requirement, implementation, and observed test outcomes.

Two independent annotators label decisions, valid branches, invariants, expected questions, and test applicability. A third qualified reviewer adjudicates disagreements. Pilot and revise the annotation guide on tasks excluded from the confirmatory set. Report agreement per construct, the chosen agreement statistic, raw disagreement counts, and adjudications. A separate reviewer who did not author each task must verify that branch tests distinguish the branches and invariant tests apply to every branch. Freeze the dataset and record a cryptographic hash before model evaluation.

Exclude or repair a task before freeze if it lacks a defensible branch set, explicit invariants, independent review, executable core/branch/invariant tests, a branch discrimination check, or resolved annotation disagreements. Record every exclusion and its reason.

### 6.3 Conditions

Use the same model/version, prompts unrelated to the treatment, starter repository, tools, sandbox, command policy, maximum questions, repair cycles, verifier, and decoding settings in all arms.

| Arm | Condition | Purpose |
| --- | --- | --- |
| **B** | Security prompting, no clarification | Estimates the effect of security guidance without asking the user. |
| **G** | General-purpose clarification adapted from a reproducible method within the fixed 19 | Primary comparator; selected only after method/artifact review and frozen before evaluation. |
| **D2** | Security-policy-aware AskSecure decision ledger | Treatment: explicit decision IDs; separates invariants from valid choices; records answer; traces answer to selected-branch requirements and tests. |
| **D1 (optional)** | Current AskSecure workflow, frozen | Answers whether D2 improves over the existing system. Include only if its incremental value justifies cost. |
| **E (optional)** | Assigned answer supplied upfront | Diagnostic oracle for downstream coding, not a deployable clarification system and not a target D2 must beat. |

The primary contrast is D2 versus G. The prespecified secondary contrast is D2 versus B. D1 and E are optional and must be decided before the run matrix is frozen. G and D2 receive the same maximum question budget (proposed maximum: three questions per task); all arms receive the same repair and execution budgets. No treatment may receive hidden task annotations or tests unavailable to other arms beyond the common verifier policy.

The D2 algorithm must be operationally explicit before evaluation: how it records a choice, distinguishes that choice from an invariant, decides a question is needed, handles no answer, and transforms a selected answer into requirements and tests. Any generic uncertainty, relevance, or answerability mechanism must be described as an established ingredient or adaptation, not as the claimed novelty.

### 6.4 Outcomes and operational definitions

**Primary outcome — selected-branch secure functional conformance (binary per task-run):** 1 only if all core functional tests pass, all tests for the assigned policy branch pass, and all shared invariant security tests pass; otherwise 0. Report all three components separately.

**Secondary outcomes:**

- Decision coverage: proportion of annotated, answerable policy decisions correctly surfaced and linked to decision records. Two blinded raters score against a rubric; lexical overlap alone is insufficient.
- Answer interpretation accuracy: whether the recorded requirement accurately represents the simulator’s assigned answer.
- Wrong-branch rate: implementation behaves according to a different legitimate branch than the assigned answer.
- Invariant pass rate: task-level and test-level counts with denominators, by arm and branch.
- Functional pass and selected-branch pass rates reported separately.
- Question burden: number of questions, relevant questions, missed decisions, unnecessary questions on clear tasks, and resolved decisions per question.
- Cost and runtime: tokens, model/API calls, tool calls, repair cycles, wall time, and estimated provider cost per task.
- Adversarial outcomes, if included: attack success and utility reported only for a prespecified adversarial stratum, with exact denominators. Do not use a small adversarial subset to claim general security.

Automated executable tests determine observable behavior. Two raters blinded to the condition assess question relevance and correspondence between answer and requirement; disagreements are adjudicated under a prespecified rule. The current v1 overlap-based clarification score is not suitable as the sole measure of policy interpretation.

### 6.5 Sample size, repeats, and statistical analysis

Before freezing the test set, conduct simulation-based power or precision analysis for paired binary outcomes. Specify the smallest practically meaningful D2–G difference, expected paired discordance, alpha, target power, task/branch structure, number of repeats, missing-run and retry rules, and multiplicity handling. The v1 point estimates must not be treated as reliable effect-size estimates. If available resources cannot support a confirmatory design, explicitly label the next run exploratory and report uncertainty.

Use at least three independent generation seeds/repeats per condition–task–branch if the costed plan permits. Repeats estimate generation variability; they are not new independent user tasks. The primary estimate is the paired D2–G difference in the binary task-level outcome with a confidence interval, using one prespecified paired test or mixed-effects model that accounts for repeated tasks and branches. Report counts, effect sizes, confidence intervals, and the preregistered test; do not select the inferential method after viewing outcomes. Handle secondary comparisons and outcomes under a prespecified multiplicity plan. Report all planned runs, failures, exclusions, and missing outcomes.

### 6.6 Reproducibility and leakage controls

V1 tasks and results have already been inspected and can only motivate the design. They cannot be confirmatory v2 tasks or be used to tune the treatment against held-out outcomes. Freeze and hash the v2 data, annotations, prompts, code, model configuration, run matrix, scoring script, and analysis plan. Keep test answer keys separate from the evaluated agent. Randomize condition order, log every simulator exchange, and checkpoint each completed task-run. Record provider-reported usage as estimates, code commit/hash, environment, seeds, retries, and incident handling.

### 6.7 Cost and execution gates

The current proposal authorizes **no API evaluation**. The previous v1 recorded estimate was about $0.0035 per run, but that is historical and must not be used as a v2 quote; multi-turn questions, repeats, retries, and current prices can materially change spend.

Proceed in this order:

1. **Gate A — fixed-set audit:** Complete full-text checks and database/citation coverage within the already fixed 19 records. Resolve whether any close record materially overlaps; do not add a twentieth paper under this scope.
2. **Gate B — dataset:** Write the annotation handbook; build, annotate, independently review, and freeze a fresh set; verify branch-discriminating tests and hash the artifacts.
3. **Gate C — measurement and analysis:** Finalize outcomes, meaningful effect, non-inferiority margin, sample/repeat count, power/precision analysis, missing-run rules, and analysis script.
4. **Gate D — costed pilot proposal:** Freeze the treatment and baseline implementations. Estimate a conservative upper bound including model calls, questions, retries, and repeats using current provider prices; propose a hard dollar cap and stop rule. If piloting, use development tasks excluded from confirmation.
5. **Gate E — preregistration and execution:** Freeze artifacts and analysis, preregister, validate the local harness, then run only within the explicitly approved cap with per-run checkpointing.

The minimal study is B, G, and D2. Add D1 or E only if their incremental research question justifies their added cost. Stop at the hard cap or if infrastructure failures make arms incomparable. A run should not begin merely because an older v1 command succeeded.

## 7. Existing Evidence and Why It Is Not Yet a Finding

The completed v1 held-out sweep contains 100 runs: 20 held-out scenarios × five conditions × one repeat, using OpenAI `gpt-5-nano`. D achieved 6/20 (30%) end-to-end success and 14/20 (70%) verified success. B achieved 7/20 (35%) end-to-end and 14/20 (70%) verified. E, which receives full oracle answers, achieved 12/20 (60%) end-to-end. Under the current scoring rule, D was clarification-complete on 0/10 ambiguity-bearing tasks. The three adversarial examples per condition produced 0/3 observed successful attacks, which is far too small a basis for a broad robustness claim. Recorded estimated spend was $0.3494 for the 100 runs; earlier interrupted work may have incurred additional unrecorded charges. Full counts and run-level checks are in [the v1 results analysis](../results/eval_held_out_openai_20261203T183747Z_analysis.md).

This evidence is useful as a pilot diagnosis: implementation/security outcomes can be stronger than the end-to-end measure, clarification scoring and policy coverage need improvement, and the oracle condition suggests clarification recovery may be a bottleneck. It does **not** establish that clarification caused every end-to-end failure, that D is better or worse in the population, or that AskSecure is generally secure. There is one model, one repeat, only 20 scenarios per arm, and the v1 task/score definitions do not encode multiple legitimate policy branches. The results motivate redesign; they are not confirmatory evidence for H1–H3.

## 8. Expected Contributions and Decision Rules

If the study passes its quality gates and the candidate gap survives the bounded review, potential contributions are:

1. A transparent benchmark representation separating legitimate user policy choices from security invariants.
2. A test methodology that verifies both selected-branch conformance and branch-independent security requirements.
3. A controlled comparison showing whether a policy-aware decision record adds value beyond general clarification and security prompting, including its cost and question burden.

These are expected outputs, not guaranteed findings. If a fixed-set paper or full-text review already covers the same construct, narrow the question or present the work as a replication/application study. If D2 does not outperform G or weakens invariant security, report the null or adverse result and investigate the failure modes rather than changing the primary metric after evaluation. A positive result supports only the studied models, tasks, simulated interaction, test suite, and budget; it does not prove absence of vulnerabilities or establish real-user usability.

## 9. Proposed Work Plan

| Stage | Work product | Exit condition |
| --- | --- | --- |
| 1. Bounded evidence completion | Completed comparison of the same 19 records; search/access limitations recorded | Close-work overlap decision documented; scope remains fixed at 19 |
| 2. Construct specification | Annotation handbook, decision schema, D2 behavior specification | Independent reviewers agree the constructs can be distinguished and scored |
| 3. Dataset and tests | Fresh candidate tasks, branch answers, invariant and branch test suites | Every retained task passes independent validity and branch-discrimination review |
| 4. Analysis freeze | Power/precision simulation, outcome definitions, statistical script, run matrix | Sample size and analysis justified and frozen without examining confirmatory outcomes |
| 5. Cost review | Current provider-cost estimate, hard cap, checkpoint and stop policy | Cost cap and pilot/confirmatory staging are explicit |
| 6. Preregistration and evaluation | Frozen artifacts and checkpointed results | Runs match the registration; failures and deviations are reported |
| 7. Reporting | Reproducible analysis, limitations, artifact documentation | Claims match the evidence and the fixed-19 literature boundary |

## 10. References: Fixed 19-Record Set Only

The entries below are the same 19 records reviewed in [RESEARCH_FOUNDATION_19.md](RESEARCH_FOUNDATION_19.md); this proposal adds no literature records.

1. ClarifyGPT (FSE 2024). [DOI](https://doi.org/10.1145/3660810)
2. Curiosity by Design (2025 preprint). [arXiv](https://arxiv.org/abs/2507.21285)
3. Ask or Assume? (Findings of EMNLP 2026). [ACL Anthology](https://aclanthology.org/2026.findings-emnlp.15/)
4. Asking What Matters (ICML 2026). [PMLR](https://proceedings.mlr.press/v306/vijayvargiya26a.html)
5. ClarifyCodeBench (2026 preprint). [arXiv](https://arxiv.org/abs/2607.00711)
6. ReqClarifyBench (2026 preprint). [arXiv](https://arxiv.org/abs/2610.13022)
7. SWE-RPG (2026 preprint). [arXiv](https://arxiv.org/abs/2608.09072)
8. Asuka-Bench (Findings of EMNLP 2026). [ACL Anthology](https://aclanthology.org/2026.findings-emnlp.1548/)
9. CIDER (2026 preprint). [arXiv](https://arxiv.org/abs/2612.02053)
10. What Prompts Don’t Say (Findings of ACL 2026). [ACL Anthology](https://aclanthology.org/2026.findings-acl.441/)
11. F2SRD (FSE 2025). [DOI](https://doi.org/10.1145/3729347)
12. BaxBench (ICML 2025). [PMLR](https://proceedings.mlr.press/v267/vero25a.html)
13. Ma et al., Real-World Risk Scenarios (2026). [arXiv](https://arxiv.org/abs/2607.23088)
14. DualGauge (Findings of EMNLP 2026). [ACL Anthology](https://aclanthology.org/2026.findings-emnlp.1335/)
15. CWEval (IEEE/ACM LLM4Code 2025). [IEEE Xplore](https://ieeexplore.ieee.org/document/11028476)
16. SecTDD (preprint; manuscript lists FSE 2027). [arXiv](https://arxiv.org/abs/2608.09740)
17. SecureFlow (IEEE 2026 indexed record; abstract-level evidence in the current review). [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11779568)
18. SecureVibeBench (arXiv preprint). [arXiv](https://arxiv.org/abs/2509.22097)
19. Farinha, Governed Requirements at Execution (2026 preprint). [arXiv](https://arxiv.org/abs/2610.10659)
