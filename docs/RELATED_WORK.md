# AskSecure Related Work & Research Positioning Matrix

This document anchors AskSecure in prior academic literature and security standards, defining the exact research gap addressed by the system and `AskSecure-Bench v1.1`.

## 1. Comparative Literature Matrix

| Work / Standard | Year / Venue | Primary Focus | What AskSecure Adopts | Key Gap AskSecure Addresses |
| :--- | :--- | :--- | :--- | :--- |
| **ClarifyGPT** | 2024 (FSE) | Detecting ambiguous code prompts and asking clarifying questions via simulated user feedback | Interactive pre-generation clarification + simulated oracle answers | Targets general functional code ambiguities rather than authorization/ownership/security specifications and policy enforcement |
| **ClarifyCodeBench** | 2026 | Evaluating ambiguity detection, early key question recall, and over-asking round adherence | Interaction quality metrics (recall vs. over-asking penalty on clear prompts) | Evaluates single-turn/algorithmic code tasks rather than multi-file secure web applications |
| **SWE-agent** | 2024 (NeurIPS) | Agent-computer interfaces for autonomous filesystem, shell, and test iteration | Structured workspace tool loop and verification feedback | Focuses on repository issue resolution without pre-build security clarification or strict policy jails |
| **AgentDojo** | 2024 (NeurIPS) | Dynamic evaluation of prompt injection and defenses in tool-using agents | Dual metrics: *Utility Under Attack* and *Attack Success Rate (ASR)* | Covers tool-use assistants rather than full web MVP code generation and authorization verification |
| **SecRepoBench** | 2025 | Benchmarking secure code completion across 27 C/C++ repositories and 15 CWEs | Joint evaluation of functional correctness + security exploit resistance | Targets C/C++ repository completion rather than interactive Python web MVP generation |
| **SECODEPLT** | 2025 (NeurIPS) | Unified evaluation of insecure coding and cyberattack capability across 44 CWEs | Executable security verification and PoC exploit mindset | Evaluates post-hoc code security rather than interactive requirements clarification |
| **BaxBench** | 2025 | End-to-end backend app correctness and dynamic exploit testing | Top-down dynamic HTTP/backend functional + security verification | Evaluates one-shot generation without clarification or policy-constrained execution |
| **MCP-Secure** | 2026 | Least-privilege runtime access control and approval-gated agent tools | Deterministic policy guardrails and approval gates outside LLM prompts | Focuses on runtime MCP tool permissions rather than end-to-end app clarification + verification |
| **SecureFlow** | 2026 | Security-aware code generation with prompting and multi-stage verification | Multi-stage security verification + bounded repair loop | Needs clear differentiation on *security-critical requirement clarification* prior to planning |
| **OWASP ASVS 5.0.0 & LLM Top 10** | 2025 | Web security verification controls & LLM risks (prompt injection, excessive agency) | Mapping security acceptance rules to ASVS/CWE and isolating untrusted inputs | Provides standards/risks rather than an automated LangGraph clarification-to-verification workflow |

## 2. Explicit Research Gap & Novelty Claim

Prior work addresses **requirement clarification** (*ClarifyGPT*, *ClarifyCodeBench*) and **agent/code security verification** (*AgentDojo*, *BaxBench*, *SecRepoBench*, *SECODEPLT*, *MCP-Secure*, *SecureFlow*) largely in isolation.

**AskSecure's central research contribution** is investigating their integration for end-to-end web MVP development:
1. Identifying **security-critical ambiguities** (record ownership, RBAC scopes, file validation, retention, auth limits) while avoiding over-asking on complete prompts.
2. Transforming confirmed user intent into **OWASP ASVS / CWE-mapped executable acceptance policies**.
3. Enforcing **deterministic workspace, command, and untrusted-data boundaries** in Python code during development and bounded repair.
4. Measuring via controlled ablations (Conditions **A–E**) whether pre-implementation clarification improves **joint functional + security success** beyond security prompting or non-interactive planning alone.
