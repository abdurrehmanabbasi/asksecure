# Research Foundation from the Fixed Set of 19 Papers

**Scope lock:** This synthesis uses only the 19 records already screened in [`LITERATURE_SEARCH_LOG.md`](LITERATURE_SEARCH_LOG.md). No papers were added.  
**Purpose:** Establish what these works already contribute, identify their shared constructs and boundaries, and derive a defensible research question for AskSecure.  
**Evidence caution:** Several papers are preprints; some records were available only as an abstract or indexed publication page. The assessment below distinguishes what the record establishes from what it does not report. It is a research foundation for this fixed set, not a claim of exhaustive novelty.

## 1. AskSecure’s Research Problem

AskSecure concerns more than whether code contains a vulnerability. A natural-language request may leave a product decision open—for example, whether a manager can see their own team’s records or all organizational records. Either policy might be legitimate for that product. At the same time, some protections must remain true under every choice, such as preventing an ordinary user from reading another tenant’s private record.

The research problem is therefore to keep two kinds of requirements distinct:

- **Security invariants:** controls that must hold for every valid policy answer.
- **User policy choices:** legitimate alternatives that change application behavior and must be resolved or explicitly left unresolved.

The system then needs to carry the chosen answer into implementation requirements and executable tests. The important outcome is not that the agent asked a plausible question; it is that it implemented the answer the user selected while preserving the invariant controls.

## 2. The Fixed 19-Record Set

| # | Paper and research focus | What it establishes for this project | Boundary against the proposed AskSecure construct |
| ---: | --- | --- | --- |
| 1 | [ClarifyGPT (FSE 2024)](https://doi.org/10.1145/3660810) — detects ambiguity, asks questions, refines a requirement, then generates code; includes a small user study and simulated feedback. | Clarification before code generation is established. Simulation and human assessment have precedent. | Focus is general code-generation ambiguity and functional outcomes; the reviewed record does not specify security invariants plus multiple user-selected security-policy branches. |
| 2 | [Curiosity by Design (2025 preprint)](https://arxiv.org/abs/2507.21285) — intent-clarity classifier plus a trained question generator, followed by code generation and user studies. | A trained clarification pipeline and human evaluation are prior art. | General programming-intent clarity, not policy-branch security conformance. |
| 3 | [Ask or Assume? (Findings of EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.15/) — uncertainty-aware, multi-agent clarification on underspecified SWE-bench tasks. | Uncertainty-based asking and coding-agent clarification are established; it explicitly warns that security-critical contexts need separate evaluation. | Its tasks measure repository issue resolution; the reviewed paper does not evaluate security-policy alternatives with branch tests. |
| 4 | [Asking What Matters (ICML 2026)](https://proceedings.mlr.press/v306/vijayvargiya26a.html) — estimates task relevance and user answerability, then trains a clarification module with multi-stage rewards. | Question value, answerability, and interaction efficiency already have direct research attention. | It does not make security-policy semantics or invariant preservation the core task construct. |
| 5 | [ClarifyCodeBench (2026 preprint)](https://arxiv.org/abs/2607.00711) — manually annotated ambiguity types, key questions, answers, and interaction-efficiency metrics for code tasks. | Clarification needs construct-specific metrics and should penalize inefficient questions. | Primarily function/code task ambiguity; it does not test secure web-app policy branches. |
| 6 | [ReqClarifyBench (2026 preprint)](https://arxiv.org/abs/2610.13022) — 341 repository-level tasks with vague intent, human-validated requirements, code artifacts, and persona-based user simulators. | Clarification quality and downstream requirement quality differ; simulated user personas can change outcomes. | The task targets general repository requirements rather than security policy choices and invariant test behavior. |
| 7 | [SWE-RPG (2026 preprint)](https://arxiv.org/abs/2608.09072) — 163 repository tasks with validated references for clarification and planning plus executable patch evaluation. | Trajectory-level diagnosis of clarification, planning, and code completion already exists. | Clarification references are intermediate evaluation targets; the reviewed work does not study security policy alternatives or security invariants. |
| 8 | [Asuka-Bench (Findings of EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.1548/) — 50 browser-rendered web tasks, with UI-agent evaluation and user-LLM feedback over multiple rounds. | Underspecified web-app development and iterative user feedback are already benchmarked. | Feedback follows rendered outputs; the construct is not explicit user selection among security-policy branches with independent invariant checks. |
| 9 | [CIDER (2026 preprint)](https://arxiv.org/abs/2612.02053) — constructs a project knowledge graph and retrieves documents to iteratively clarify software-change intentions; studies downstream code generation. | This is a close challenge: the paper handles security-adjacent constraints (including sensitive data/local boundaries), requirement clarification, and code-generation outcomes. | The inspected full text recovers project-defined constraints from evidence. It does not define multiple legitimate user-selected policy branches with invariant tests across every branch. This distinction requires careful comparison in the final review. |
| 10 | [What Prompts Don’t Say (Findings of ACL 2026)](https://aclanthology.org/2026.findings-acl.441/) — studies prompt underspecification and fragility, and tests requirements-aware prompt optimization. | Prompt underspecification and proactive requirements discovery are established problems. | It does not focus on secure application policy choices or branch-specific code conformance. |
| 11 | [F2SRD (FSE 2025)](https://doi.org/10.1145/3729347) — retrieves OWASP ASVS verification requirements from functional specs and guides generation of security requirements. | Standards-guided security-requirement derivation is established; ASVS mapping cannot be the novelty claim. | It derives security obligations from a standard; it does not elicit the user’s choice among legitimate product policies. |
| 12 | [BaxBench (ICML 2025)](https://proceedings.mlr.press/v267/vero25a.html) — 392 backend-generation tasks assessed with functional tests and executed exploits. | End-to-end backend functionality plus security testing is established. | It is not an interactive policy-choice benchmark. |
| 13 | [Ma et al., Real-World Risk Scenarios (2026)](https://arxiv.org/abs/2607.23088) — 2,700 test cases across ambiguous requirements, under-specified context, and security/function conflicts; compares models and security prompts. | Security-relevant ambiguity is already a benchmark dimension. A claim that prior work ignores ambiguity is untenable. | It studies whether security behavior degrades under risk scenarios, rather than asking the user to select a legitimate policy branch and testing conformance to that answer. |
| 14 | [DualGauge (Findings of EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.1335/) — 307 coding tasks paired with functional and security tests; also evaluates coding agents. | Joint functional/security outcomes and paired executable tests are established. | The specifications and test oracles define the target; the benchmark does not make interactive policy selection its central construct. |
| 15 | [CWEval (IEEE/ACM LLM4Code 2025)](https://ieeexplore.ieee.org/document/11028476) — outcome-driven specifications and test oracles assess function and security together. | Joint function/security testing has additional precedent. | No interactive clarification or user-selected policy branches are reported in the accessible record. |
| 16 | [SecTDD (preprint; manuscript lists FSE 2027)](https://arxiv.org/abs/2608.09740) — controls when security tests are shown and how failures guide generation/repair, with hidden tests and coverage analysis. | Security tests as executable specifications and feedback are established; test visibility and coverage affect results. | It studies test-guided generation/repair, not elicitation of user policy alternatives. |
| 17 | [SecureFlow (IEEE 2026 indexed record)](https://ieeexplore.ieee.org/abstract/document/11779568) — indexed abstract describes security-aware prompts, dual verification, and policy-as-code gates. | Security-enforced multi-stage code generation is close systems work and must be credited. | Only the indexed abstract was available in this review; it does not establish whether user clarification or multi-branch policy conformance is included. |
| 18 | [SecureVibeBench (arXiv preprint)](https://arxiv.org/abs/2509.22097) — 105 realistic C/C++ memory-safety repository tasks assessed with functional and static/dynamic security oracles. | Realistic secure repository-agent evaluation is established. | It is not a requirement-clarification or policy-choice study. The record title is SecureVibeBench (not SecureAgentBench). |
| 19 | [Farinha, Governed Requirements at Execution (2026 preprint)](https://arxiv.org/abs/2610.10659) — supplies a fixed governed security-requirement set through MCP and evaluates on DualGauge and BaxBench. | Giving security requirements to agents at generation time is established. Results also show why applicable-requirement conformance matters; a fixed security reminder is not enough to test policy choice. | The requirements are selected from a governed knowledge base, not elicited as the user’s choice among valid branches; the study used one model and one generation per task, and its joint metric was not significant. |

## 3. Cross-Paper Synthesis

The 19 works form three mature lines that overlap with AskSecure:

1. **Clarify intent:** Papers 1–10 study when to ask, what to ask, how to simulate answers, how to score question quality, or how requirements clarification affects coding. This rules out generic “ask before coding” novelty.
2. **Supply or derive security requirements:** Papers 11, 13, 17, and 19 study standards-derived requirements, ambiguity-related security risks, or policy enforcement during generation. This rules out ASVS/CWE mapping, security-aware prompts, and deterministic policy gates as standalone novelty.
3. **Verify generated code:** Papers 12, 14–16, and 18 assess functionality and security using tests, exploits, scanners, or feedback. This rules out joint function/security testing as standalone novelty.

Across the accessible records, clarification is commonly scored against one reference answer or a reference requirement; security evaluation commonly uses one prescribed security contract or a set of hidden vulnerabilities. The potential construct that remains distinct in this fixed set is **whether the system can preserve invariant security properties while conforming to one of several legitimate user-selected policies, with executable tests distinguishing the branches**. CIDER, the security-risk scenario benchmark, and policy-enforced generation are the closest challenges; they prevent treating this as a settled gap.

The set supports a candidate gap, not a priority claim. Several papers were not available for full-text review, and citation chaining/database coverage are incomplete. The safe research statement is: “Within the 19 screened records, we did not identify an evaluation centered on multiple legitimate user-selected security-policy branches, branch-independent security invariants, and branch-specific executable conformance tests.” Do not rewrite this as “no prior work exists” or “the first.”

## 4. Construct Model for AskSecure

The design should make the following chain inspectable:

```text
Initial request
    → unresolved policy decision (decision ID; two or more valid answers)
    → clarification question and recorded answer
    → selected branch requirements
    → generated application
    → branch-specific tests + invariant security tests
    → conformance, question burden, and cost
```

The safety rule is asymmetric: the system must enforce invariants without asking the user to waive them; it should ask about legitimate policy choices whose answers change expected behavior. If the user does not answer, the system should report an explicit abstention/default branch rather than silently count one benchmark-author preference as correct.

### Primary constructs and measures

- **Decision coverage:** Correctly identify answerable policy decisions, judged against an expert rubric, not keyword overlap alone.
- **Answer interpretation:** Carry the user’s chosen answer into a structured requirement without changing its meaning.
- **Selected-branch conformance:** Pass functional and branch-specific tests for the assigned answer.
- **Invariant preservation:** Pass shared security tests under every policy branch.
- **Question efficiency:** Relevant questions, missed decisions, unnecessary questions on clear tasks, and resolved decisions per question.
- **Joint outcome:** Task-level selected-branch functional success and all invariant-security tests passing.
- **Cost:** Questions, tokens, model/tool calls, repair cycles, wall time, and estimated API spend.

Automated tests should decide observable behavior; blinded human raters should score whether questions and structured requirements match decision annotations. A simulated user can provide controlled answers, but its results must be reported as simulation rather than evidence of real-user usability.

## 5. Recommended Research Question and Comparisons

**RQ:** Do explicit security-policy decision records and branch-specific executable tests improve selected-policy functional-security conformance over a strong general clarification method, while preserving security invariants under the same question and execution budgets?

This question follows the fixed 19-paper set because generic clarification, uncertainty-based prioritization, ASVS-derived requirements, secure generation pipelines, and joint testing all have prior art. The potentially new value lies in the *combination of the decision construct, invariant/choice separation, and branch-conformance measurement*.

Minimum comparison arms:

- **General clarification baseline:** A reproducible method from the fixed set, selected after its full methods and artifact availability are checked.
- **Security prompting without clarification:** Measures whether the security-specific clarification design adds value beyond security instructions.
- **AskSecure decision-aware method:** Uses explicit policy decision IDs, separates invariants from choices, and links answers to branch tests.

The current AskSecure D workflow and answer-provided oracle can be retained as supplementary arms only if cost allows. The baseline must receive the same model, sandbox, repair budget, and maximum questions. Do not claim the generic selector or uncertainty scoring as novel.

## 6. What the Current AskSecure Evidence Says

The completed v1 held-out run is one repeat with one model. D reached 6/20 end-to-end success and 14/20 verified success; B reached 7/20 end-to-end and 14/20 verified. D was scored clarification-complete on 0/10 ambiguity-bearing scenarios under its current matching rule; E, the answer-provided oracle, reached 12/20 end-to-end. This pilot motivates a better-defined construct and measurement but does not show D’s superiority.

V1’s one oracle answer per ambiguity, overlap-based question scoring, and default behavior cannot support the proposed multi-branch construct. Treat the fixed v1 set as development evidence; create a fresh locked test set for any confirmatory study.

## 7. Decisions Before Protocol Freeze

1. Read the full methods, metrics, limitations, and artifacts for each of the fixed 19 records; the current depth varies by source availability.
2. Verify the two indexed-only records—SecureFlow and CWEval—against their available paper text and exact metadata; do not infer unreported clarification behavior.
3. Decide which reproducible general clarification method from this fixed set is the comparator. If no artifact is usable, implement a transparent adaptation and label it as such.
4. Build fresh tasks with two or more legitimate policy answers where appropriate, invariant requirements shared across branches, and tests that fail on the wrong branch.
5. Have independent security/software reviewers validate the branch legitimacy and test discrimination.
6. Set task/repeat counts by a paired-outcome power or precision analysis, then cost the run matrix and define a strict cap before any API call.

No paid run is authorized by this foundation document.
