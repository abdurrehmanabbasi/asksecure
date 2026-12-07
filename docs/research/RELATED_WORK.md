# AskSecure Related Work and Positioning

**Status:** Bounded working map from the Gate A search. It is not a full systematic review and does not establish novelty. See the [search log](LITERATURE_SEARCH_LOG.md), [novelty audit](NOVELTY_AUDIT.md), and [proposed protocol v2](PROTOCOL_V2.md).

## 1. Nearby Work

| Work | What it studies | Consequence for AskSecure |
| --- | --- | --- |
| [ClarifyGPT (FSE 2024)](https://doi.org/10.1145/3660810) | Detects ambiguity, asks clarifying questions, refines requirements, and evaluates code generation with human and simulated feedback. | General clarification-enabled code generation is established. |
| [Curiosity by Design (2025 preprint)](https://arxiv.org/abs/2507.21285) | A coding assistant detects under-specified requests and generates clarification questions; reports user studies. | A clarification-enabled coding assistant alone is not a new contribution. |
| [Ask or Assume? (Findings of EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.15/) | Studies uncertainty-aware clarification-seeking coding agents on underspecified SWE-bench tasks. | Generic uncertainty-aware asking is a close methodological baseline. |
| [Asking What Matters (ICML 2026)](https://proceedings.mlr.press/v306/vijayvargiya26a.html) | Studies task relevance and user answerability and trains a reward-driven clarification module to reduce question volume. | Impact, relevance, answerability, and question efficiency are already active research topics. |
| [ClarifyCodeBench (2026 preprint)](https://arxiv.org/abs/2607.00711) | Benchmarks ambiguity types, key questions, answers, and question efficiency for code generation. | Clarification quality and interaction burden need explicit measurement. |
| [ReqClarifyBench (2026 preprint)](https://arxiv.org/abs/2610.13022) | Evaluates repository-level requirements clarification with simulated users, requirement artifacts, and code evaluation. | Simulated-user clarification benchmarks exist; AskSecure must validate its own simulator and task constructs. |
| [SWE-RPG (2026 preprint)](https://arxiv.org/abs/2608.09072) | Benchmarks requirement clarification and planning in coding-agent trajectories with executable patch evaluation. | Integrating clarification, planning, and code evaluation is already being benchmarked. |
| [Asuka-Bench (Findings of EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.1548/) | Evaluates underspecified intent and multi-round refinement for browser-rendered web projects. | Web app generation plus iterative feedback overlaps with AskSecure’s setting. |
| [CIDER (2026 preprint)](https://arxiv.org/abs/2612.02053) | Uses project-asset retrieval and reasoning to clarify software change intentions into requirements. | Requirement clarification can be grounded in project context; the proposed AskSecure focus is security-policy choices. |
| [What Prompts Don’t Say (Findings of ACL 2026)](https://aclanthology.org/2026.findings-acl.441/) | Studies prompt underspecification, instability, and requirements-aware prompt optimization. | Prompt underspecification itself is not a novel problem. |
| [F2SRD (FSE 2025)](https://doi.org/10.1145/3729347) | Derives security requirements from functional specifications using retrieved OWASP ASVS requirements. | ASVS-guided security-requirement generation alone is not a defensible novelty claim. |
| [BaxBench (ICML 2025)](https://proceedings.mlr.press/v267/vero25a.html) | Evaluates backend generation with functional tests and executed security exploits. | End-to-end backend and joint function/security evaluation is established. |
| [Ma et al., Real-World Risk Scenarios (2026)](https://arxiv.org/abs/2607.23088) | Studies ambiguous requirements, under-specified operational context, and security/function conflicts in code generation. | Avoid claiming that prior code-security work ignores ambiguity. |
| [DualGauge (Findings of EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.1335/) | Pairs functional and security tests for code-generation tasks. | Paired function/security evaluation is not itself new. |
| [CWEval (IEEE/ACM LLM4Code 2025)](https://ieeexplore.ieee.org/document/11028476) | Outcome-driven benchmark evaluates functionality and security together using task specifications and test oracles. | Joint functional-security evaluation has multiple established benchmarks. |
| [SecTDD (preprint; manuscript lists FSE 2027)](https://arxiv.org/abs/2608.09740) | Studies security tests as executable specifications and feedback during generation and repair. | Executable security tests and test feedback are active work; distinguish branch-specific policy tests from generic test feedback. |
| [SecureFlow (IEEE 2026)](https://ieeexplore.ieee.org/abstract/document/11779568) | Describes security-aware prompting, dual verification, and policy-as-code gates for secure generation in CI/CD. | A security-enforced multistage generation pipeline is close systems work; inspect full paper and verify metadata before comparison. |
| [SecureVibeBench (arXiv preprint)](https://arxiv.org/abs/2509.22097) | Benchmarks 105 realistic C/C++ memory-safety repository tasks with functional and static/dynamic security oracles. | Secure repository-agent assessment is established; it does not study interactive requirement clarification. |
| [Farinha, Governed Requirements at Execution (2026 preprint)](https://arxiv.org/abs/2610.10659) | Supplies governed security requirements to generators and evaluates code against security benchmarks. | Security requirements can already be delivered into generation workflows. |

## 2. What AskSecure v1 Actually Establishes

AskSecure-Bench v1.1 and the implemented workflow combine clarification, policy-constrained development, independent tests, and bounded repair. The completed 100-run held-out sweep is feasibility evidence from one repeat on one model. AskSecure D had 6/20 end-to-end successes and 14/20 verified successes; security-prompting B had 7/20 end-to-end and 14/20 verified. D’s clarification completeness was 0/10 on the ambiguity-bearing held-out tasks under the current matching rule. The full-spec oracle E had 12/20 end-to-end successes. These results do not establish that D outperforms the baselines.

The v1 benchmark has one recorded oracle answer per ambiguity, primarily scores question matching using keyword/semantic overlap, and defaults to least privilege when a decision is missed. It cannot reliably distinguish a wrong security assumption from a legitimate policy choice different from the benchmark author’s answer. The three adversarial held-out tasks are too few to support broad attack-resistance claims. See the [reproducible v1 analysis](../results/eval_held_out_openai_20261203T183747Z_analysis.md).

## 3. Candidate Research Gap (Unconfirmed)

The remaining candidate question is whether **security-policy-specific decision records and branch-specific executable tests add value over a strong general-purpose clarification method**. Each policy choice would have multiple legitimate answers, be separated from security invariants that apply to every branch, and map to tests for the selected answer.

This remains unconfirmed. The searched work overlaps with clarification, uncertainty-aware question selection, iterative web-app refinement, secure generation, and test feedback. The candidate distinction is the combination of (a) multiple valid user-selected security-policy branches, (b) invariant constraints across those branches, and (c) executable tests for conformance to the selected branch. The full review must determine whether prior work already covers that combination.

Do not present impact × uncertainty or question prioritization as novel. If retained, adapt established clarification methods and compare against a strong general-purpose baseline.

## 4. Claim Discipline

- Do not claim AskSecure is the first system to integrate clarification and security.
- Do not claim novelty from LangGraph, ASVS/CWE labels, prompt injection, test generation, or an agentic workflow alone.
- Do not tune v2 prompts, ranking, thresholds, or task selection using the inspected v1 held-out set.
- Report v1 as a one-model, one-repeat pilot. No significance or general security guarantee follows from it.
- Make only a bounded claim about selected-policy conformance if the completed literature review and a fresh confirmatory study support it.

## References

- Mu et al., *ClarifyGPT*, FSE 2024. [ACM DOI](https://doi.org/10.1145/3660810).
- Darji and Lutellier, *Curiosity by Design*, 2025 preprint. [arXiv:2507.21285](https://arxiv.org/abs/2507.21285).
- Edwards and Schuster, *Ask or Assume?*, Findings of EMNLP 2026. [ACL Anthology](https://aclanthology.org/2026.findings-emnlp.15/).
- Vijayvargiya et al., *Asking What Matters*, ICML 2026. [PMLR proceedings](https://proceedings.mlr.press/v306/vijayvargiya26a.html).
- Fang et al., *ClarifyCodeBench*, 2026 preprint. [arXiv:2607.00711](https://arxiv.org/abs/2607.00711).
- Chen et al., *ReqClarifyBench*, 2026 preprint. [arXiv:2610.13022](https://arxiv.org/abs/2610.13022).
- Zhou et al., *SWE-RPG*, 2026 preprint. [arXiv:2608.09072](https://arxiv.org/abs/2608.09072).
- Wang et al., *Asuka-Bench*, Findings of EMNLP 2026. [ACL Anthology](https://aclanthology.org/2026.findings-emnlp.1548/).
- Fang et al., *CIDER*, 2026 preprint. [arXiv:2612.02053](https://arxiv.org/abs/2612.02053).
- Yang et al., *What Prompts Don’t Say*, Findings of ACL 2026. [ACL Anthology](https://aclanthology.org/2026.findings-acl.441/).
- Lian et al., *F2SRD*, FSE 2025. [ACM DOI](https://doi.org/10.1145/3729347).
- Vero et al., *BaxBench*, ICML 2025. [PMLR proceedings](https://proceedings.mlr.press/v267/vero25a.html).
- Ma et al., *Rethinking Security in LLM Code Generation through Real-World Risk Scenarios*, 2026. [arXiv:2607.23088](https://arxiv.org/abs/2607.23088).
- Patir et al., *DualGauge*, Findings of EMNLP 2026. [ACL Anthology](https://aclanthology.org/2026.findings-emnlp.1335/).
- CWEval, IEEE/ACM LLM4Code 2025. [IEEE Xplore](https://ieeexplore.ieee.org/document/11028476).
- Liang et al., *SecTDD*, preprint whose manuscript lists an FSE 2027 conference date. [arXiv:2608.09740](https://arxiv.org/abs/2608.09740).
- SecureFlow, IEEE 2026. [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11779568).
- Chen et al., *SecureVibeBench*, arXiv preprint. [arXiv:2509.22097](https://arxiv.org/abs/2509.22097).
- Farinha, *Applying Security by Design at the Point of Execution*, 2026 preprint. [arXiv:2610.10659](https://arxiv.org/abs/2610.10659).
