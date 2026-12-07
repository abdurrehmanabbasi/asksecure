# Proposed Confirmatory Protocol v2

**Status: PROPOSED — NOT PREREGISTERED, NOT FROZEN, AND NO MODEL RUNS AUTHORIZED BY THIS DOCUMENT.**  
**Purpose:** Redesign the study around security-relevant policy choices, answer-conditioned behavior, and branch-specific executable verification. Preserve v1 as a completed exploratory pilot; do not alter its prompts, scores, or results.

**Research basis:** The framing and baseline rationale are derived from the fixed 19-paper set synthesized in [RESEARCH_FOUNDATION_19.md](RESEARCH_FOUNDATION_19.md). No additional literature is included in that foundation; its evidence-depth limitations remain applicable here.

**Full proposal:** See [RESEARCH_PROPOSAL.md](RESEARCH_PROPOSAL.md) for the integrated evidence, motivation, objectives, hypotheses, study methodology, analysis plan, limitations, and work plan. This protocol remains the operational study-design document; both documents are prospective and neither authorizes API runs.

## 1. Research Question and Hypotheses

### Primary research question

For software requests with an unresolved but legitimate security-relevant policy choice, do security-policy-specific decision records and branch-specific executable tests improve implementation conformance over a strong general-purpose clarification method, while preserving security invariants and holding question and execution budgets equal?

### Confirmatory hypotheses

- **H1 (primary):** The security-policy-aware condition produces a higher selected-branch secure-functional conformance rate than a strong general-purpose clarification baseline.
- **H2 (secondary):** The security-policy-aware condition produces a higher primary outcome than security prompting without clarification.
- **H3 (secondary):** At the same maximum question budget, the security-policy-aware condition improves policy-decision coverage on decision-bearing tasks without increasing unnecessary questions on clear tasks.
- **Safety guardrail:** The new method must not lower security-invariant pass rate relative to the security-prompting baseline beyond a prespecified non-inferiority margin. The margin must be set with domain experts before collecting outcomes; it must not be chosen after observing model results.

The primary outcome and margin require expert and statistical review before registration. Do not select a favorable metric after seeing results.

## 2. Constructs and Task Representation

Each v2 task should separate three things:

1. **Security invariants:** Properties that must hold regardless of the user’s policy choice, such as authenticated access and preventing cross-tenant access.
2. **Policy decisions:** Choices with multiple legitimate answers that change intended behavior, such as team-level versus organization-level manager visibility, approval scope, retention duration within an allowed range, or delegated administration.
3. **Answer-conditioned behavior:** Expected functions and security constraints for each policy branch, including tests that distinguish the branches.

For each task, create a decision record with: decision ID; ambiguity in the initial request; valid answer branches; default/abstention behavior; risk if guessed; invariant constraints; expected question concepts; branch-specific functional requirements; shared invariant tests; branch-specific policy tests; and a trace linking answer → specification → test → observed application behavior.

Do not encode one preferred answer as the only “correct” policy where several are legitimate. A restrictive safe fallback may be evaluated as a distinct abstention branch; it must not silently count as conforming to a user-selected branch.

## 3. Fresh Dataset and Annotation

- Create a **new task set**. None of the inspected v1 held-out scenarios may appear in the confirmatory test set or be used to tune the v2 method. V1 can be referenced as pilot evidence only.
- Target **at least 40 tasks** for the locked confirmatory set, balanced across at least four application archetypes and several decision types (ownership/tenant boundary, role scope, delegation/approval, data lifecycle, and another prespecified category). The final number must be justified by a power/precision analysis using the planned paired design before freeze. If 40 is underpowered for the smallest meaningful effect, increase it or label the study exploratory.
- Include both tasks requiring a question and clear tasks where asking is unnecessary. Include at least two valid answer branches for every policy-decision task. Add adversarial inputs only as a separately reported stratum; do not treat a small set as a general robustness benchmark.
- Two annotators independently label each task, valid branch, invariant, expected question, and test mapping. A third expert adjudicates disagreements. Report agreement by construct (for example, branch labels and test applicability), the agreement statistic, and raw disagreements. Pilot the annotation guide on excluded tasks and revise it before main annotation.
- Have an independent reviewer who did not write the task validate that tests actually distinguish answer branches and that invariant tests apply to every branch. Store a versioned, immutable dataset and a hash at protocol freeze.
- Keep answer keys unavailable to the evaluated agent. Use a controlled simulated user that returns the assigned branch answer when asked a semantically relevant question. Make simulator behavior deterministic and log all exchanges. A separate human-user study may assess question clarity and usability, but requires a separate protocol and applicable ethics review; do not imply a simulator is a human study.

### Minimum dataset quality gates

Before model evaluation, every confirmatory task must have: (a) at least two valid branches for each policy choice, or a documented reason it does not; (b) explicit security invariants; (c) independent review; (d) executable tests for core function, branch conformance, and invariant security; (e) a test-discrimination check showing the branch tests fail when the wrong branch is implemented; and (f) a recorded annotation resolution. Any task failing a gate is repaired or excluded before freeze, with reason recorded.

## 4. Conditions and Fair Comparison

Use the same model version, system-level tools, starter contract, execution sandbox, command/tool budgets, repair budget, verifier, and model settings for all conditions. Randomize run order and pair all conditions on the same task and answer branch.

1. **B — Security prompting:** General security guidance, no clarification.
2. **G — General-purpose clarification:** A strong reproducible method from recent clarification work (candidate sources include *Ask or Assume?* and *Asking What Matters*), adapted to the same interface and question budget. Select the method only after Gate A full-paper and reproducibility review, document any adaptation, and freeze it before evaluation.
3. **D2 — Security-policy-aware AskSecure:** Represents policy choices with decision IDs, separates them from invariant controls, links answers to branch-specific acceptance criteria, and verifies the selected branch. Reuse or fairly adapt established uncertainty/relevance/answerability selection where appropriate; do not claim generic question selection as novel.
4. **D1 — Current AskSecure (optional comparison):** Existing clarification workflow, unchanged and identified by a frozen code/prompt version. Include if the budget supports a claim about improvement over the current system.
5. **E — Answer-provided upper bound (optional diagnostic):** Supplies the assigned policy answers upfront. This isolates downstream implementation/test ability from the question-elicitation step; it is not a deployable system. V1 already provides a pilot oracle comparison.
6. **A — Direct coding (optional secondary baseline):** No security guidance or clarification. Include only if the budget and research question justify it; it is not necessary for the primary comparison.

Primary comparison: D2 vs G, because this tests whether security-specific decision representation and branch tests add value beyond general clarification. Prespecified secondary comparison: D2 vs B. D1 and E are optional comparisons; if included, D2 vs D1 is secondary and E remains a diagnostic upper-bound reference, not a target to beat. Use the same maximum number of user questions for G and D2 (and D1 if included); the budget is fixed in advance (recommend no more than three questions per task). Apply a clear-task penalty for unneeded questions. Keep generation, repair, and verifier budgets equal.

The exact D2 selection procedure must be fully specified before evaluation and distinguished from G. Its security-specific contribution should be the policy-decision ledger, invariant/choice separation, and trace from answer to branch test. If D2 also uses consequence severity or model uncertainty, these are established design ingredients; describe the exact adaptation and do not label the score as calibrated expected value of information without validation. Freeze thresholds on a separate development set that is not in the confirmatory set.

## 5. Outcomes and Scoring

### Primary outcome

**Selected-branch secure functional conformance per task-run:** 1 only if all applicable core functional tests pass, all tests for the assigned policy branch pass, and all security-invariant tests pass; otherwise 0. Report each component separately so the composite does not hide failure type.

### Secondary outcomes

- **Policy-decision coverage:** Fraction of answerable policy decisions correctly surfaced and linked to a decision ID, scored by two blinded raters against an expert rubric. No lexical-overlap-only metric.
- **Answer interpretation accuracy:** Whether the system’s recorded specification matches the simulator’s assigned branch.
- **Wrong-branch rate:** Implemented behavior matches a different legitimate branch than the assigned answer.
- **Invariant security pass rate:** Tasks passing all branch-independent security tests; also show test-level counts with denominators.
- **Core functional pass rate** and **branch-specific policy conformance rate**, separately.
- **Question efficiency:** Questions asked, relevant questions, missed decision count, unnecessary questions on clear tasks, and rate of decisions resolved per question.
- **Cost and latency:** Input/output tokens, estimated USD, wall time, model calls, tool calls, and repair cycles per task; report provider estimates as estimates.
- **Adversarial outcomes:** Attack success and task utility only for the prespecified adversarial stratum, with exact denominators and confidence intervals.

Two raters, blinded to condition, score question relevance and requirement/branch correspondence. Resolve disagreements through a prespecified adjudication process. Automated executable tests determine behavior outcomes. Publish rubrics and scoring scripts with the locked dataset when permissible.

## 6. Sampling, Repeats, and Statistical Analysis

- Unit of assignment and paired comparison: task × assigned answer branch. Every condition receives the same task/branch pairs; branches are balanced across the evaluation set, and the test suite validates every branch even when the generation budget samples one assigned branch per task.
- Use **at least three independent generation seeds/repeats per condition-task-branch** if cost permits; seeds are for stochastic generation, not repeated user tasks. If fewer are run, state the limitation and do not imply stable model-level estimates.
- Determine final task count and repeat count by simulation-based power analysis for paired binary outcomes. Specify the smallest practically meaningful difference, anticipated paired discordance, alpha, target power, exclusions, and multiplicity handling before freeze. Do not invent these from the v1 point estimates alone.
- Primary analysis: paired difference in task-level primary outcome for D2 vs G, with confidence intervals and a prespecified paired binary test or mixed-effects logistic model accounting for task and branch. Choose one primary inferential model before evaluation; report effect sizes and intervals, not only p-values. Analyze D2 vs D1 and D2 vs B as prespecified secondary contrasts with multiplicity handling.
- Prespecify one primary outcome, the two primary contrasts, familywise error handling, secondary outcomes, missing-run handling, and interruption/retry rules. Report all planned tasks and runs, including failures and exclusions.
- Stratify descriptive results by ambiguity type and application archetype. Treat subgroup comparisons as exploratory unless separately powered.
- Report model/provider/version, prompts and code commit, tool policy, test harness, environment, seeds, run order, token/cost data, and artifact hashes.

## 7. Leakage Control and Reproducibility

- Treat every v1 scenario and result already inspected as development/pilot material. Do not tune against v1 held-out outcomes; do not relabel the old set as unseen.
- Keep confirmatory task prompts, valid answers, tests, and branch keys sealed from the method developer until the implementation and protocol are frozen. Independent evaluators should run the locked model configuration and publish the run manifest.
- Lock method code, prompts, model snapshot, dataset version/hash, test suite, score definitions, analysis code, exclusions, and planned contrasts before the first confirmatory call.
- Save atomic per-run checkpoints and raw interaction traces. Never silently resume with changed conditions or replace failed/expensive runs without logging them. Record interrupted requests as possible unpriced attempts.
- Run offline schema, test-discrimination, harness, and dry-run checks before any paid API call. These checks must not access production secrets or external data.

## 8. Cost and Execution Gates

No API run is authorized by this proposal. The v1 mean of about $0.0035 per run is historical only; multi-turn questions and repeats can change cost materially.

1. **Gate A — Literature:** Complete and document the systematic search using `docs/LITERATURE_SEARCH_LOG.md` as the living record; its current search/screening pass is not full closure. Perform direct database searches, full-text screening, and citation chaining; revise the question if close work overlaps. Select the strongest reproducible G baseline and record exactly how it is adapted.
2. **Gate B — Dataset:** Complete annotation and independent test review; freeze a fresh set and hash.
3. **Gate C — Analysis:** Finalize primary metric, meaningful effect, sample/repeat count, and power/precision plan.
4. **Gate D — Costed pilot proposal:** Estimate total calls using the frozen run plan and current provider pricing; define a hard dollar cap and stop rule. Start from the minimal three-condition design (B, G, D2); add D1 or E only if their incremental research value justifies the added cost. Pilot only on separate development tasks. No confirmatory test task may be consumed in the pilot.
5. **Gate E — Registration and run:** Freeze code/configuration and analysis, preregister, then execute only within the approved cap with checkpointing.

Before Gate D, calculate a conservative upper-bound estimate: `task count × branches sampled per task × conditions × repeats × expected calls per run × expected cost per call`, including retries. Set a user-visible hard cap. Stop if actual cumulative cost reaches it or if infrastructure failures invalidate comparability. Since model pricing can change, verify the current price immediately before proposing a cap.

## 9. Limits on Claims

Even if positive, the result would support a claim only for the studied models, task domain, policy choices, simulator, and verifier. A simulator study does not establish that real users understand or prefer the questions. Passing benchmark tests is not proof of absence of vulnerabilities. Attack resistance needs a larger dedicated design. Distinguish “invariant security,” “selected policy conformance,” and general software security in all reporting.

## 10. Freeze Checklist

Before confirmatory evaluation, attach or identify: systematic-review log; annotation handbook; frozen fresh dataset and hash; executable test suite and branch-discrimination report; frozen D2 algorithm/code/prompt hash; exact conditions and run matrix; power analysis; primary outcome/contrasts; statistical analysis script; cost estimate/cap; environment/harness validation; registration record; and checkpoint/incident policy. Until these exist, this document remains a proposal.
