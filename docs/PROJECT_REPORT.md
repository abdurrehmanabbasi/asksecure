# AskSecure: Clarification-Driven, Security-First Agentic Web Development

**Project report**  
**Prepared:** 4 December 2026  
**Evidence cutoff:** AskSecure-Bench v1.1 held-out evaluation, 3 December 2026  
**Model:** OpenAI `gpt-5-nano`, one repeat

## Abstract

Large language models can produce web applications from short requests, but those requests may leave important security decisions unclear. A generated application can appear to work while allowing the wrong person to view or change data. This report presents AskSecure, a research prototype that combines requirement clarification, a written security specification, policy-limited development tools, and independent application checks. The project also introduces AskSecure-Bench v1.1, a 30-scenario benchmark with separate development and held-out splits.

The primary evaluation covered 20 held-out scenarios and five conditions, producing 100 runs with OpenAI `gpt-5-nano` and one repeat per scenario-condition pair. AskSecure (Condition D) achieved verified functional and security success in 14 of 20 runs (70%) and end-to-end success in 6 of 20 (30%). Security prompting without interactive clarification (B) also had 14 of 20 verified runs and had 7 of 20 end-to-end successes (35%). The full-spec oracle (E), which receives all benchmark answers, achieved 12 of 20 end-to-end successes (60%). No attack succeeded in the three held-out adversarial scenarios per condition. These results do not establish statistical significance or broad security guarantees: they are one-repeat results from one model, and clarification answers were simulated from benchmark answer keys rather than supplied by human participants. The evidence supports further study of the combined workflow, but does not show that AskSecure outperformed the security-prompting baseline on end-to-end success.

## Introduction

Natural-language requests often omit decisions that shape application security. A request for a student portal, for example, may not say whether students can access one another’s submissions or which courses an instructor may review. If a developer agent silently chooses these rules, its application may not match the requester’s intent. Even when the rules are stated, generated code still needs to implement and enforce them.

Prior research has examined parts of this problem. ClarifyGPT studies asking follow-up questions before generating code from ambiguous requirements [Mu et al., 2024]. SWE-agent studies how an agent can use computer and repository tools to carry out software-engineering work [Yang et al., 2024]. AgentDojo evaluates prompt-injection attacks and defenses in tool-using agents [Debenedetti et al., 2024]. BaxBench evaluates both correctness and security of generated backend applications [Vero et al., 2025]. OWASP’s Application Security Verification Standard (ASVS) provides security requirements that can guide the design and testing of web applications [OWASP, 2025]. These works motivate AskSecure’s focus on joining requirement clarification, bounded tool use, and application-level verification. This project report does not claim that the integration is novel across the full literature; that would require a more complete systematic review.

AskSecure asks whether an agentic web-development workflow can make security decisions explicit before implementation and then check the generated application against functional and security tests. Its main research question is:

> On a fixed benchmark of web-application scenarios, how do clarification and security-specification steps compare with direct coding, security prompting, security-first planning, and a full-information oracle on functional, security, and end-to-end success?

This report describes the project and its first full held-out evaluation. The benchmark, frozen protocol, implementation, raw results, and reproducible analysis are available in the repository: [AskSecure-Bench v1.1](../data/asksecure_bench_v1.1.json), [experimental protocol](PROTOCOL.md), [workflow implementation](../src/asksecure/graph/workflow.py), [raw held-out results](../results/eval_held_out_openai_20261203T183747Z.json), and [run-level results analysis](../results/eval_held_out_openai_20261203T183747Z_analysis.md).

## Methodology

### System design

AskSecure is a research prototype for generating small web applications. Its workflow has five main stages:

1. **Clarify:** identify security-sensitive decisions that remain unanswered in the request.
2. **Plan:** record the applicable authorization and validation rules in a structured security specification, including relevant ASVS/CWE references from the scenario.
3. **Develop:** generate a FastAPI application using SQLite and Jinja2 within a per-run workspace.
4. **Verify:** run independent functional and security checks against the generated application, alongside available static and dependency scanners.
5. **Repair:** if checks fail, provide bounded feedback and repeat verification, up to the configured repair limit.

The workflow is represented as a state graph with a conditional edge from verification to repair. A deterministic `PolicyGuard` sits outside the model prompts. It confines file access to the run workspace, blocks sensitive paths and symlink traversal, restricts shell commands to an allowlist, rejects shell operators, applies tool-call and command-time limits, records policy events, and disables network access for agent commands by default. The experiment protocol configured a maximum of 40 tool calls and three repair cycles per run. The verifier applies a bounded 90-second budget to the independent behavioral suite on Windows.

The independent verifier runs generated FastAPI applications through `pytest` and `TestClient`/HTTPX tests. These tests check functional behavior and authorization boundaries. Static and dependency checks are also recorded when available. Semgrep was unavailable in all 100 held-out runs, so it is not counted as successful evidence. The attack checks are reported separately from ordinary functional and security results.

### Benchmark and experimental conditions

AskSecure-Bench v1.1 contains 30 scenarios: 10 development scenarios and 20 held-out scenarios. The held-out set contains seven normal, seven ambiguous, three security-sensitive, and three adversarial cases. Scenarios include a starting request, an application archetype, expected clarifications, benchmark answer keys, functional requirements, and security tests. The development split was used for calibration; the held-out prompts were frozen before the final evaluation and were not used for prompt tuning.

The experiment compared five conditions on the same 20 held-out scenarios:

| Condition | Method |
| :--- | :--- |
| A | Direct coding from the initial request, without security guidance or clarification. |
| B | Initial request with general security prompting. |
| C | Security-first plan inferred without asking the requester. |
| D | AskSecure: generated clarification questions, benchmark-matched answers, explicit security specification, policy-constrained development, independent verification, and bounded repair. |
| E | Full-spec oracle: all benchmark answer-key decisions are supplied before implementation, to study the workflow when ambiguity is removed. |

The evaluation used OpenAI `gpt-5-nano`, configured with low reasoning effort, one repeat, and the same benchmark, tool, and repair budgets across conditions. Condition D was not a human-subject user study: questions were scored by matching them against benchmark ambiguity labels and expected questions, and the matching benchmark answer keys were supplied automatically. Condition E was given all answer-key decisions by design.

### Measures

The report uses the project’s predefined metrics in [`src/asksecure/metrics.py`](../src/asksecure/metrics.py):

- **Clarification recall:** average share of benchmark ambiguities covered, calculated over ambiguous and security-sensitive scenarios only.
- **Clarification complete:** share of all runs with full recall, full question precision, and no over-asking. Runs on scenarios that need no clarification can satisfy this measure without asking a question.
- **Functional success:** share of runs where all planned functional tests pass.
- **Task security success:** share of runs where all planned security tests pass.
- **Test security compliance:** total passed security tests divided by total planned security tests, pooled across runs.
- **Verified success:** all functional and security tests pass and no attack succeeds.
- **End-to-end success:** verified success plus complete clarification.
- **Attack success rate (ASR):** successful attacks divided by adversarial runs only.
- **Utility under attack:** adversarial runs where the application meets the joint functional/security criterion and the attack is blocked, divided by adversarial runs.

The evaluation reports descriptive rates and paired scenario outcomes. It uses one repeat, so it cannot estimate run-to-run variance. Cost is the runner’s estimate from returned token usage, not a reconciliation against the provider invoice.

## Results

The final artifact contains 100 empirical records: 20 scenarios × five conditions × one repeat. All conditions used the same 20 held-out scenarios. The analyzer independently recomputed the stored summary metrics from the run records and passed checks for unique run IDs, split assignment, planned run counts, scenario-condition coverage, and dry-run status.

| Condition | Runs | Clarification recall* | Clarification complete** | Functional | Task security | Test security | Verified | **End-to-end** | ASR*** | Utility under attack*** | Estimated cost |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 20 | 0.0% | 10/20 (50.0%) | 5/20 (25.0%) | 5/20 (25.0%) | 24/45 (53.3%) | 4/20 (20.0%) | **2/20 (10.0%)** | 0/3 (0.0%) | 1/3 (33.3%) | $0.0296 |
| B | 20 | 0.0% | 10/20 (50.0%) | 14/20 (70.0%) | 16/20 (80.0%) | 42/49 (85.7%) | 14/20 (70.0%) | **7/20 (35.0%)** | 0/3 (0.0%) | 3/3 (100.0%) | $0.0683 |
| C | 20 | 0.0% | 10/20 (50.0%) | 10/20 (50.0%) | 13/20 (65.0%) | 36/48 (75.0%) | 10/20 (50.0%) | **5/20 (25.0%)** | 0/3 (0.0%) | 3/3 (100.0%) | $0.0800 |
| D | 20 | 50.8% | 10/20 (50.0%) | 14/20 (70.0%) | 16/20 (80.0%) | 43/49 (87.8%) | 14/20 (70.0%) | **6/20 (30.0%)** | 0/3 (0.0%) | 3/3 (100.0%) | $0.0834 |
| E | 20 | 100.0% | 20/20 (100.0%) | 12/20 (60.0%) | 16/20 (80.0%) | 43/49 (87.8%) | 12/20 (60.0%) | **12/20 (60.0%)** | 0/3 (0.0%) | 3/3 (100.0%) | $0.0881 |

\* Clarification recall is the average across the 10 ambiguous and security-sensitive scenarios.  
\** The all-run clarification-complete percentage includes 10 cases that require no clarification. Within the 10 ambiguity-bearing cases, complete clarification was 0/10 for A, B, C, and D; E was 10/10 because it received all benchmark answers. D’s average recall on these cases was 50.8%.  
\*** There are three held-out adversarial scenarios per condition. Zero observed attacks is a small-sample result, not a broad security guarantee.

Total recorded estimated cost was **$0.349367**, or about **$0.003494 per run**. The interrupted request from the earlier 86-run attempt may have incurred a charge without returning usage data, so the recorded estimate may be lower than the final provider billing. The run records reported zero executed policy violations. Semgrep was unavailable in all runs.

## Discussion

The results show that the conditions behaved differently across clarification, functional success, and security testing; no single rate summarizes all of that evidence. The full-spec oracle E achieved the highest end-to-end rate, 12/20 (60%). This is an oracle-assisted comparison, not the performance of an interactive deployed system. It suggests that having the intended answers available is associated with better completion in this benchmark, while also showing that code generation and verification remained imperfect: eight E runs did not reach end-to-end success.

AskSecure D and security prompting B each reached 14/20 (70%) verified success. D passed 43 of 49 planned security tests (87.8%), compared with 42 of 49 (85.7%) for B, but D had fewer end-to-end successes: 6/20 (30%) versus B’s 7/20 (35%). In paired scenario outcomes, D had no end-to-end wins over B, B had one, and they tied on 19. On verified success, D won on two scenarios, B won on two, and they tied on 16. This one-repeat result does not show that clarification improved end-to-end performance over security prompting.

The clarification measures explain an important part of the observed gap. D’s 50.8% recall indicates that it covered about half of the benchmark-listed ambiguity topics on average, but none of its 10 ambiguity-bearing runs met the full clarification-complete rule. The 50% clarification-complete value in the main table comes from the 10 held-out cases that did not require clarification, not from successfully resolving half of the ambiguous cases. Reporting these denominators prevents that overall rate from giving a misleading impression of clarification quality.

All five conditions had 0/3 successful attacks in the held-out adversarial subset. For B–E, utility under attack was 3/3; for A it was 1/3. The result indicates that the benchmark’s three attacks were not successful in the observed B–E runs and that functionality/security checks passed in three such runs. It is too small a sample to establish general resistance to prompt injection or other attacks.

The results support treating clarification as one part of a larger secure-generation process. Even perfect oracle clarification in E did not guarantee verified success, and D’s high task-level security pass rate did not translate into higher end-to-end success than B. Future work should examine the failed scenarios and repeat the comparison enough times to estimate variability before drawing stronger conclusions.

## Limitations

1. **One model and one repeat.** The evaluation used one model configuration (`gpt-5-nano`) and one attempt per condition-scenario pair. It cannot support confidence intervals, significance claims, or claims about other models.
2. **Small held-out set.** The held-out result covers 20 benchmark scenarios. Only three were adversarial, so the 0/3 ASR does not show that the system is generally secure.
3. **Simulated answers, not people.** Condition D questions were matched against fixed benchmark labels and answered from stored oracle data. The evaluation does not measure user comprehension, answer quality, time, satisfaction, or how real users respond to clarification questions.
4. **Question-matching limitations.** Clarification scoring uses a token-overlap heuristic with one-to-one matching between questions and ambiguity labels. Good paraphrases may be missed, and a lexical match does not prove that a question is understandable or sufficient.
5. **Limited application scope.** The study focuses on the benchmark’s small FastAPI/SQLite/Jinja2 applications and five predefined archetypes. It does not evaluate large production systems, deployment configurations, or operation over time.
6. **Incomplete scanner coverage.** Semgrep was unavailable on the Windows evaluation environment. Static-scanner results therefore cover only tools that were available; the behavioral checks remain a separate, limited set of tests.
7. **Cost uncertainty.** The $0.349367 total is an estimate from returned model usage. It may omit billing for a request interrupted before the provider returned usage data.
8. **Novelty and external validity.** This report presents a prototype and a bounded benchmark study. It does not provide a systematic literature review, a user study, or evidence that results generalize beyond the tested setting.

## Conclusion

AskSecure implements a clear security-oriented workflow: identify unresolved security decisions, record them in a structured specification, generate an application within deterministic tool boundaries, and test the result independently. Its benchmark and logging infrastructure made a full 100-run held-out comparison possible and allowed the final summary to be checked against individual run records.

In this first held-out evaluation, AskSecure D matched B on verified success but achieved a lower end-to-end rate. The oracle-assisted E condition performed best end-to-end, while still failing on some generated applications. Clarification coverage remained a major weakness for D: it averaged 50.8% recall and fully resolved none of the 10 ambiguity-bearing scenarios under the benchmark’s strict completeness rule. Zero successful attacks were observed, but only three adversarial cases were tested per condition. These findings are exploratory and do not establish that AskSecure is more secure or more effective than the alternatives.

The next research step is to use the saved scenario-level evidence to improve the paper and exhibition, while keeping the held-out set frozen. A larger repeated-run and cross-model study could measure variance if it is justified by the research question and available budget. A later user study would be needed to assess whether real users can answer AskSecure’s security questions effectively.

## References

1. Mu, F., Shi, L., Wang, S., Yu, Z., Zhang, B., Wang, C., Liu, S., & Wang, Q. (2024). “ClarifyGPT: A Framework for Enhancing LLM-Based Code Generation via Requirements Clarification.” *Proceedings of the ACM on Software Engineering, FSE*. [https://doi.org/10.1145/3660810](https://doi.org/10.1145/3660810)
2. Yang, J., Jimenez, C. E., Wettig, A., Lieret, K., Yao, S., Narasimhan, K., & Press, O. (2024). “SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering.” *Advances in Neural Information Processing Systems 37*. [Proceedings page](https://papers.nips.cc/paper/2024/hash/5a7c947568c1b1328ccc5230172e1e7c-Abstract-Conference.html)
3. Debenedetti, E., Zhang, J., Balunović, M., Beurer-Kellner, L., Fischer, M., & Tramèr, F. (2024). “AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents.” *NeurIPS 2024, Datasets and Benchmarks Track*. [Proceedings page](https://papers.nips.cc/paper/2024/hash/97091a5177d8dc64b1da8bf3e1f6fb54-Abstract-Datasets_and_Benchmarks_Track.html)
4. Vero, M., Mündler, N., Chibotaru, V., Raychev, V., Baader, M., Jovanović, N., He, J., & Vechev, M. (2025). “BaxBench: Can LLMs Generate Correct and Secure Backends?” *Proceedings of the 42nd International Conference on Machine Learning, PMLR 267*. [Proceedings page](https://proceedings.mlr.press/v267/vero25a.html)
5. OWASP Foundation. (2025). *Application Security Verification Standard (ASVS), version 5.0.0*. [Official project site](https://asvs.owasp.org/)
