# AskSecure Novelty Audit

**Date:** 2026-12-04  
**Status:** Preliminary focused audit; not a systematic literature review.  
**Decision:** Do not yet make a “first,” “novel,” or superiority claim. Refine the research question, then complete the search and build a fresh evaluation set before spending on new model runs.

The detailed comparison of the fixed 19 screened records is in [RESEARCH_FOUNDATION_19.md](RESEARCH_FOUNDATION_19.md). No literature beyond those 19 was added to that synthesis.

## Executive Assessment

The initial broad contribution—integrating requirement clarification with secure code generation and verification—is not sufficiently differentiated by itself. Clarification benchmarks and systems already exist, paired functional/security evaluation exists, and security requirements can already be derived from functional requirements using OWASP ASVS. More recent papers also examine ambiguity and risk in code-generation tasks. See [related work](RELATED_WORK.md).

There is a narrower question worth checking against the full literature: **Do security-policy-specific decision records and branch-specific executable tests add measurable value over strong general-purpose clarification methods when a software request leaves a legitimate policy choice undecided?** The first pass did not include several directly relevant 2026 clarification papers, so this remains an especially provisional candidate.

The distinction is important. Some security properties are invariants (for example, a caller must not read another tenant’s private record). Other decisions are product policy (for example, whether a manager may view records for their own team or the entire organization). The system should enforce invariants without asking permission to be secure, while asking the user about legitimate choices that change behavior. The v1 dataset’s single oracle answer for each ambiguity cannot yet evaluate this distinction reliably.

## Literature-Based Audit

| Proposed claim | Audit finding | Disposition |
| --- | --- | --- |
| “Prior work does not combine clarification and secure code generation.” | Too broad. Clarification is well studied in software tasks; newer work addresses security ambiguity and security-aware code generation. | Withdraw. Describe the precise setting and task dimensions instead. |
| “The clarification → planning → code chain is itself new.” | Not defensible. SWE-RPG annotates clarification and planning in repository-level code-agent trajectories; Asuka-Bench evaluates underspecified web tasks with multi-round refinement. | Treat the end-to-end chain and interactive web-app setting as prior art. |
| “ASVS/CWE-mapped security requirements are novel.” | Not defensible as stated. F2SRD (FSE 2025) derives security requirements from functional requirements using retrieved ASVS verification requirements. | Treat standards mapping as design infrastructure, not the core novelty. |
| “Policy-enforced secure generation and joint security/function checks are new as a system.” | Not defensible broadly. SecureFlow describes policy-as-code gates and dual verification; CWEval and DualGauge evaluate functionality and security together. | Credit these pipelines and benchmarks; focus any contribution on the user-selected policy branch and its conformance. |
| “Functional and security success are jointly measured here for the first time.” | Not defensible. BaxBench and DualGauge provide closely related end-to-end or paired functional-security assessment. | Credit prior benchmarks and define a narrower contribution. |
| “Branch-specific executable security tests alone are novel.” | Not established. DualGauge pairs function/security tests; SecTDD studies security tests as executable specifications and feedback during generation/repair. | The review must establish whether tests for multiple legitimate user-selected policy branches have been studied; test feedback alone is not a novelty claim. |
| “Clarification should improve secure application generation.” | A hypothesis, not a result. In the current pilot D does not exceed B: verified success is 14/20 for both and end-to-end success is 6/20 for D versus 7/20 for B. | Test prospectively on a new sealed set with repeated paired runs. |
| “Prioritizing questions by uncertainty, impact, or answerability is novel.” | Not defensible. [Ask or Assume?](https://arxiv.org/abs/2603.26233) studies uncertainty-aware clarification in coding agents; [Asking What Matters](https://proceedings.mlr.press/v306/vijayvargiya26a.html) studies task relevance and user answerability; [ClarifyCodeBench](https://arxiv.org/abs/2607.00711) measures efficient key-question behavior. | Treat these as relevant prior methods and baselines. The possible contribution must be about security-policy semantics and branch conformance, if the literature review confirms that gap. |
| “The v1 study shows clarification works.” | It does not establish that. On ambiguity-bearing held-out tasks, current D is scored clarification-complete on 0/10; the full-information oracle E reaches 12/20 overall end-to-end success. | Treat v1 as diagnostic evidence of a measurement and method problem. Do not tune on it. |
| “Zero ASR shows the system is robust.” | Three adversarial held-out scenarios per condition are insufficient for broad robustness claims. | Report only the observed count and expand adversarial coverage in a separately powered study. |

The [Gate A search log](LITERATURE_SEARCH_LOG.md) records 19 screened sources, including [ClarifyGPT](https://doi.org/10.1145/3660810), [Ask or Assume?](https://aclanthology.org/2026.findings-emnlp.15/), [Asking What Matters](https://proceedings.mlr.press/v306/vijayvargiya26a.html), [SWE-RPG](https://arxiv.org/abs/2608.09072), [Asuka-Bench](https://aclanthology.org/2026.findings-emnlp.1548/), [CIDER](https://arxiv.org/abs/2612.02053), [F2SRD](https://doi.org/10.1145/3729347), [DualGauge](https://aclanthology.org/2026.findings-emnlp.1335/), [CWEval](https://ieeexplore.ieee.org/document/11028476), [SecureFlow](https://ieeexplore.ieee.org/abstract/document/11779568), and [SecTDD](https://arxiv.org/abs/2608.09740). This is a bounded search using accessible indexed sources, not a completed database systematic review; preprints must be distinguished from peer-reviewed proceedings in the final paper.

## Recommended Research Question

**RQ:** For software requests with security-relevant policy choices left open, does decision-aware clarification improve selected-policy functional-security conformance compared with security prompting and the current clarification workflow, when all methods receive the same interaction and execution budgets?

Possible secondary questions:

1. Does selecting questions by their expected effect on executable acceptance criteria reduce missed policy decisions at a fixed question budget?
2. Does clarification preserve secure defaults and invariant controls when users choose less restrictive—but still legitimate—policies?
3. What is the interaction cost (questions, tokens, latency, and dollars) per additional policy-conformant task?

Do not present impact × uncertainty, uncertainty-aware asking, task relevance, or answerability as new in themselves. If retained in AskSecure, treat this as a prespecified adaptation of existing clarification approaches and compare against a strong general-purpose clarification baseline. The candidate distinction is the security-specific decision representation, invariant constraints, and branch-specific executable conformance test—not the generic question-ranking heuristic.

## Candidate Contribution (Conditional)

If the systematic review confirms the gap and the prospective study supports it, a defensible contribution could be:

1. A dataset of security-relevant policy ambiguities with multiple valid answers, invariant security constraints, answer-conditioned expected behavior, and branch-specific executable tests.
2. A controlled adaptation of clarification methods to security-policy decisions, evaluated against a strong general-purpose clarification baseline under the same question budget.
3. An evaluation of whether security-specific decision records and branch tests improve selected-branch conformance without weakening invariants, compared with relevant baselines and an answer-provided upper bound.

This is a candidate research package, not a claim that the current repository has completed any of these contributions. The current v1 benchmark remains useful as a system prototype and pilot artifact; v2 must be independently annotated and must not reuse inspected v1 held-out tasks as final test items.

## Audit Steps Before Any New Paid Run

1. Run a documented systematic search across ACM Digital Library, IEEE Xplore, Scopus/Web of Science, arXiv, ACL Anthology, and relevant security/software-engineering proceedings. Record queries, dates, inclusion criteria, duplicates, screening, and citation chaining.
2. Read full texts of the nearest papers, especially ClarifyGPT, Ask or Assume?, Asking What Matters, ClarifyCodeBench, ReqClarifyBench, F2SRD, DualGauge, and security-ambiguity work. Check whether any already includes multi-answer security policies and answer-branch tests.
3. If a close study covers the proposed gap, update the question; do not try to preserve a novelty claim by changing labels.
4. Create and independently annotate fresh v2 tasks. Freeze the task set, answer branches, tests, exclusions, metric definitions, and analysis before the confirmatory model run.
5. Use a costed pilot only after those artifacts are ready. The v1 average cost is a rough historical reference, not a reliable forecast for a multi-turn v2 run.

## Decision

Proceed with **protocol redesign and dataset specification**, not further prompt tuning or a repeat of the 100-run sweep. The proposed protocol is in [PROTOCOL_V2.md](PROTOCOL_V2.md). It is a design document only: it does not authorize or start paid runs.
