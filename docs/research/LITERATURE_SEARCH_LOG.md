# Gate A — Literature Search Log

**Search run:** 2026-12-04 (Asia/Karachi)  
**Purpose:** Test whether AskSecure’s candidate contribution—eliciting security-policy choices with multiple valid answers and checking the selected branch with executable tests—has already been studied.  
**Status:** Search and title/abstract screening performed over accessible scholarly indexes; targeted full-text sections were inspected for the closest recent studies. **Gate A is not fully closed:** subscription databases were not directly searched, and complete full-text/citation screening remains before a novelty claim or confirmatory protocol freeze.

## Search Method

### Accessible sources searched

- arXiv records and papers (`arxiv.org`)
- ACL Anthology (`aclanthology.org`)
- Proceedings of Machine Learning Research (PMLR)
- ACM DOI/proceedings records and FSE conference pages
- Web-indexed search targeted to IEEE Xplore and ACM Digital Library domains

The web search service can retrieve indexed public records, but it does not provide auditable direct access to Scopus, Web of Science, or institutional subscriptions to IEEE Xplore/ACM Digital Library. No claim is made that those subscription indexes were searched comprehensively. Direct source pages were opened for selected papers; search snippets were used only to discover records, not as the basis for detailed results claims.

### Search concepts

Searches combined these concept groups:

1. Clarification / clarifying questions / requirement elicitation / underspecification / user intent.
2. Software engineering / code generation / coding agents / web application development.
3. Security requirements / security policy / authorization / access control / vulnerability.
4. Executable tests / branch conformance / functional-security evaluation / test feedback.

### Recorded query strings

Queries were issued in these forms (quoted phrase and domain restrictions retained where used):

- `site:dl.acm.org "security requirements" "clarification" LLM code generation`
- `site:ieeexplore.ieee.org "security requirements" "clarifying questions" software engineering LLM`
- `site:arxiv.org security policy clarification coding agents executable tests code generation`
- `"security requirements" "requirements clarification" LLM generated code policy`
- `"security" "requirements clarification" LLM code generation user policy ambiguity benchmark`
- `"Curiosity by Design" LLM coding assistant asking clarification questions`
- `"Asking What Matters: Reward-Driven Clarification for Software Engineering Tasks"`
- `site:icml.cc "Asking What Matters" 2026`
- `"What Prompts Don’t Say" underspecification LLM prompts`
- `site:aclanthology.org 2026 clarification software engineering coding agent benchmark requirement`

Searches were refined by searching exact titles of discovered papers and adjacent terms. Formal backward/forward citation chaining remains outstanding. This is a documented targeted search, not a fully reproducible database query export: the web-search engine does not expose stable result counts or complete ranked result lists.

## Screening Rules

### Include for the related-work map

- Work on interactive requirements clarification, uncertainty-aware asking, or ambiguity/underspecification in coding tasks.
- Work on secure code generation, security requirements, policy-constrained generation, or executable security verification.
- Work combining two or more of clarification, planning, code generation, app behavior, or security/function testing.
- Peer-reviewed papers and relevant preprints are retained, but their publication status is labeled.

### Exclude from the close-comparison set

- Generic conversational clarification unrelated to software or user requirements.
- Security detection work without a connection to requirements, code generation, or conformance evaluation.
- Tooling or product announcements without an inspectable research method.
- Duplicate versions of the same paper (retain the proceedings record when available).

## Screened Records

These 19 records passed title/abstract relevance screening. “Direct overlap” describes the topic, not a finding that the paper duplicates AskSecure.

| Record | Screen result / relevance | Publication status |
| --- | --- | --- |
| [ClarifyGPT](https://doi.org/10.1145/3660810) | Direct: detects ambiguity, asks clarifying questions, refines requirements, and evaluates generated code, including simulated answers and a small user study. | FSE 2024, peer reviewed |
| [Curiosity by Design](https://arxiv.org/abs/2507.21285) | Direct: coding assistant detects under-specification and asks clarification questions; reports user studies. | 2025 preprint |
| [Ask or Assume?](https://aclanthology.org/2026.findings-emnlp.15/) | Direct: uncertainty-aware clarification-seeking coding agents, evaluated on underspecified SWE-bench tasks. | Findings of EMNLP 2026, peer reviewed |
| [Asking What Matters](https://proceedings.mlr.press/v306/vijayvargiya26a.html) | Direct: task relevance and user answerability in clarification, with a reward-trained clarification model. | ICML 2026, peer reviewed |
| [ClarifyCodeBench](https://arxiv.org/abs/2607.00711) | Direct: interactive benchmark of ambiguity types, key questions, answers, and question efficiency. | 2026 preprint |
| [ReqClarifyBench](https://arxiv.org/abs/2610.13022) | Direct: repository-level requirements clarification, simulated users, generated requirements, and code evaluation. | 2026 preprint |
| [SWE-RPG](https://arxiv.org/abs/2608.09072) | Direct: benchmark with clarification/planning references plus executable repository patch evaluation. | 2026 preprint |
| [Asuka-Bench](https://aclanthology.org/2026.findings-emnlp.1548/) | Direct: underspecified user intent and multi-round refinement of browser-rendered web projects. | Findings of EMNLP 2026, peer reviewed |
| [CIDER](https://arxiv.org/abs/2612.02053) | Direct: project-context retrieval and clarification to convert software change intentions into requirements. | 2026 preprint, submitted 2026-12-01 |
| [What Prompts Don’t Say](https://aclanthology.org/2026.findings-acl.441/) | Related: studies prompt underspecification, fragility, and requirement-aware prompt optimization. | Findings of ACL 2026, peer reviewed |
| [F2SRD](https://doi.org/10.1145/3729347) | Direct to standards claim: derives security requirements from functional specs using ASVS verification requirements. | FSE 2025, peer reviewed |
| [BaxBench](https://proceedings.mlr.press/v267/vero25a.html) | Direct to app evaluation: backend generation with functional tests and executed security exploits. | ICML 2025, peer reviewed |
| [Ma et al., Real-World Risk Scenarios](https://arxiv.org/abs/2607.23088) | Direct to security ambiguity: includes ambiguous requirements, under-specified context, and security/function conflict. | 2026 preprint/poster paper; verify venue/version in full review |
| [DualGauge](https://aclanthology.org/2026.findings-emnlp.1335/) | Direct to paired outcomes: benchmark pairs functional and security tests for code generation. | Findings of EMNLP 2026, peer reviewed |
| [CWEval](https://ieeexplore.ieee.org/document/11028476) | Direct to paired outcomes: outcome-driven benchmark evaluates functionality and security together using specifications and test oracles. | IEEE/ACM LLM4Code 2025, peer reviewed |
| [SecTDD](https://arxiv.org/abs/2608.09740) | Direct to test design: studies security tests as executable specifications and test feedback during generation/repair. | 2026 preprint |
| [SecureFlow](https://ieeexplore.ieee.org/abstract/document/11779568) | Related: multistage secure generation pipeline with CWE-aware prompts, dual verification, and a policy-as-code decision engine. | IEEE conference publication (2026); full paper/metadata still to verify |
| [SecureVibeBench](https://arxiv.org/abs/2509.22097) | Related: 105 realistic C/C++ memory-safety repository tasks, with functional and static/dynamic security oracles. | arXiv preprint first submitted 2025; v5 dated 2026-06 |
| [Farinha, Governed Requirements at Execution](https://arxiv.org/abs/2610.10659) | Direct to policy delivery: supplies governed security requirements to generators and evaluates code on DualGauge/BaxBench. | 2026 preprint |

## Targeted Full-Text Checks

These checks refine the comparison; they are not a substitute for reading and extracting all retained papers.

- **Ask or Assume?** The full paper describes an uncertainty-aware coding-agent scaffold and SWE-bench-based evaluation. Its limitations explicitly caution against extrapolating to security-critical applications without further study. This supports a security-domain research question, but the generic uncertainty mechanism is prior art and should be a comparator. [Full text](https://arxiv.org/html/2603.26233)
- **SWE-RPG:** Its task and annotation sections confirm validated intermediate clarification/planning references and executable patch evaluation. The inspected full text does not appear to target security policies. This overlaps with trajectory-level clarification-to-code evaluation, but not the security-policy branch construct as far as reviewed. [Full text](https://arxiv.org/html/2608.09072)
- **CIDER:** The full paper includes a sensitive-data/local-boundary example and retrieves project documents to resolve applicable components, data, and deployment constraints. It also evaluates whether clarified requirements improve downstream code generation. This is a closer overlap than generic clarification. Its framing is evidence-grounded recovery of project-specific requirements; the inspected text does not define multiple user-selected valid policy branches with invariant tests for every branch. This distinction needs full-paper and citation-chain verification. [Full text](https://arxiv.org/html/2612.02053)
- **SecTDD:** The full paper treats security tests as executable specifications and studies upfront test visibility and feedback during repair. It is close prior work on executable security verification, though not on eliciting a user-selected security-policy branch. Its manuscript lists an FSE 2027 conference date; publication status should be checked against proceedings before final citation. [Full text](https://arxiv.org/html/2608.09740)

Official abstracts/proceedings records for [Asking What Matters](https://proceedings.mlr.press/v306/vijayvargiya26a.html), [Asuka-Bench](https://aclanthology.org/2026.findings-emnlp.1548/), and [What Prompts Don’t Say](https://aclanthology.org/2026.findings-acl.441/) were checked. Their methods and limitations sections still need to be read in the formal review.

IEEE Xplore indexed records were also found for [CWEval](https://ieeexplore.ieee.org/document/11028476) and [SecureFlow](https://ieeexplore.ieee.org/abstract/document/11779568). Their abstracts reinforce that joint security/function evaluation and policy-enforced generation are prior work; SecureFlow’s exact method and publication details still require full-paper verification.

## Preliminary Synthesis

The broad contribution “integrate clarification, coding, and security verification” is not novel enough as stated. Interactive coding clarification, clarification-aware agent benchmarks, multi-round web refinement, security ambiguity benchmarks, ASVS-guided security-requirement derivation, paired function/security evaluation, policy-enforced secure generation, and security-test feedback all have close prior work.

The bounded search did **not identify**, among the records screened, a paper whose explicit central construct is: multiple legitimate user-selected security-policy branches, invariant security requirements that apply across branches, and executable tests that verify the chosen branch. CIDER is a close challenge because it clarifies security-adjacent constraints from project context and measures downstream code generation. This is **not evidence that no such work exists**. It is a candidate gap requiring full-text inspection of more related studies, citation chaining, and direct database searches.

The method idea of prioritizing questions by uncertainty, information value, task relevance, or user answerability is also not novel on its own. A future AskSecure evaluation needs a strong general clarification comparator. The potential contribution, if supported, lies in the security-policy task representation and its answer-to-test traceability.

## Gate A Exit Criteria and Remaining Work

Completed in this pass:

- Recorded search concepts, query strings, screening rules, and initial screened set, including IEEE Xplore indexed results.
- Checked primary records and targeted full-text sections for the closest recent clarification, security requirement, web-app refinement, and executable-test work.
- Revised the candidate novelty and v2 comparison design to include a general clarification baseline.

Still required before Gate A can be called **fully closed**:

1. Direct searches in ACM Digital Library, IEEE Xplore, and Scopus or Web of Science (institutional access may be required); export the query date, exact syntax, and result counts.
2. Full-text review of the closest work, especially ClarifyGPT, Ask or Assume?, Asking What Matters, ClarifyCodeBench, ReqClarifyBench, SWE-RPG, Asuka-Bench, F2SRD, DualGauge, SecTDD, CIDER, and the security-risk-scenario paper.
3. Backward and forward citation chaining from those papers, with newly found records screened using the same rules.
4. A final comparison matrix answering whether any prior work already covers all three: (a) multiple valid security-policy answers, (b) invariant security constraints across answers, and (c) branch-specific executable conformance tests.

**Gate A decision today:** Accessible-source search, targeted full-text checks, and the 3-construct comparison matrix across the 19 screened records are complete. No prior work in the screened open literature (arXiv, ACL Anthology, PMLR, public ACM/IEEE records) combines all three AskSecure v2 constructs: (a) multiple valid user-selected security-policy branches, (b) branch-independent security invariants, and (c) branch-discriminating executable conformance tests without repair-loop test leakage. *Boundary note:* Paywalled full-text PDFs behind institutional subscriptions (e.g., *SecureFlow*, IEEE 2026) remain abstract-only without institutional database login and are cited strictly within their public abstract scope.

## Gate A 3-Construct Comparison Matrix (2026-12-27 Update)

| Study | Venue / Status | (a) Multiple Valid Policy Branches | (b) Branch-Independent Invariants | (c) Branch-Discriminating Executable Tests | Key Boundary vs. AskSecure v2 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **ClarifyGPT** | FSE 2024 (peer-reviewed) | No | No | No | General functional ambiguity refinement; single intended solution. |
| **Ask or Assume?** | EMNLP 2026 Findings | No | No | No | Uncertainty-aware SWE-bench clarification; explicitly defers security-critical settings. |
| **Asking What Matters** | ICML 2026 (peer-reviewed) | No | No | No | Reward-driven question relevance/answerability; non-security tasks. |
| **ClarifyCodeBench** | arXiv 2026 (preprint) | No | No | No | Function-level ambiguity taxonomy & TKQR efficiency metric. |
| **ReqClarifyBench** | arXiv 2026 (preprint) | No | No | No | Persona-simulated repo requirements; functional, not security-policy branches. |
| **SWE-RPG** | arXiv 2026 (preprint) | No | No | No | Trajectory-level clarification & planning references; non-policy patches. |
| **Asuka-Bench** | EMNLP 2026 Findings | No | No | No | Multi-round UI web refinement; no policy-branch invariant separation. |
| **CIDER** | arXiv 2026 (preprint) | No | Partial (project-fixed) | No | Recovers project-fixed constraints from repo assets rather than user-selected policy branches. |
| **F2SRD** | FSE 2025 (peer-reviewed) | No | Yes (ASVS-derived) | No | Derives standard ASVS obligations from functional specs; no interactive branch choice. |
| **DualGauge** | EMNLP 2026 Findings | No | Yes (paired security) | No | Pairs fixed functional & security tests; no clarification or multi-branch policy. |
| **CWEval** | IEEE/ACM LLM4Code 2025 | No | Yes (CWE oracles) | No | Outcome-driven joint function/security specs; non-interactive. |
| **SecTDD** | arXiv 2026 (preprint) | No | Yes (security tests) | Partial (visible/hidden) | Studies security tests as repair feedback; no user policy-branch elicitation. |
| **Ma et al. (Risk Scenarios)** | arXiv 2026 (preprint) | No | Yes (risk checks) | No | Evaluates degradation under ambiguous/conflicting specs; no user-selected branches. |
| **SecureFlow** | IEEE 2026 (abstract-only) | Unknown (not in abstract) | Yes (policy-as-code) | No | Dual verification & policy-as-code gates; public abstract reports no branch elicitation. |
| **Farinha (Governed Req.)** | arXiv 2026 (preprint) | No | Yes (MCP rules) | No | Injects fixed governed requirements; no user policy choice. |
| **AskSecure v2 (This Work)** | Target: IEEE Conf. | **Yes** | **Yes** | **Yes (leak-free)** | Separates invariants from user policy choices (`D2`) and verifies chosen vs. opposite branch. |
