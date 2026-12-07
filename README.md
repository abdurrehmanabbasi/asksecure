# AskSecure: Clarification-Driven, Security-First & Policy-Constrained Agentic Web Development

**AskSecure** is an agentic software engineering and evaluation platform that converts incomplete natural-language web MVP requests into verified **FastAPI + Jinja2 + SQLite** applications by:
1. Detecting security-critical ambiguities (record ownership, RBAC scopes, deadlines, file upload rules) before code generation.
2. Converting confirmed answers into **OWASP ASVS / CWE-mapped** security specifications and acceptance tests.
3. Enforcing workspace, command, budget, and untrusted-data controls in a deterministic **Python Policy Layer** (`PolicyGuard`).
4. Running **independent verification** (`pytest` + `HTTPX`, AST checks, `Bandit`, `pip-audit`) with a **bounded 3-cycle repair loop**.
5. Evaluating Conditions **A–E** reproducibly on **`AskSecure-Bench v1.1`** (30 scenarios: `10 dev` / `20 held_out`).

---

## Repository Structure

```text
asksecure/
├── app.py                   # 5-tab Streamlit Exhibition Stage, Interactive Builder & Research GUI
├── run_asksecure.py         # Zero-install CLI launcher
├── data/                    # AskSecure-Bench v1.1 (JSON, CSV, README, archived v1.0 zip)
├── docs/                    # Research foundation, novelty audit, protocols, report & Master Log
├── logs/                    # Immutable JSONL Master Research & Iteration Log
├── results/                 # Canonical empirical & dry-run tables, analysis & archive_dev/
├── scripts/                 # Dataset validator and empirical results analyzer
├── src/asksecure/           # Core package (policy, graph, archetypes, baselines, verifier, llm)
└── tests/                   # Automated unit & integration test suite
```

---

## Quick Start

### 1. Environment Setup (Python 3.12+)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Copy `.env.example` to `.env` and set `OPENAI_API_KEY` (default: `gpt-5-nano`) and optionally `OPENROUTER_API_KEY` (`openai/gpt-oss-20b`, `qwen/qwen-2.5-7b-instruct`).

### 2. Verify Dataset & Run Tests
```powershell
python scripts/validate_dataset.py
python -m pytest -v
```

### 3. Exhibition Demos (GUI & CLI)
Launch the interactive **Streamlit Exhibition Stage** (zero API calls required for playgrounds & replay):
```powershell
python -m streamlit run app.py
```
Launch the live browser **IDOR vs. AskSecure HTTP Preview Server** (`http://127.0.0.1:8765`):
```powershell
python run_asksecure.py serve-preview
```
Run the terminal exhibition demo:
```powershell
python run_asksecure.py demo --provider dry-run
```

### 4. Controlled Experiments (Conditions A–E)
```powershell
# Pipeline verification (no API cost)
python run_asksecure.py eval --split held_out --conditions A,B,C,D,E --provider dry-run

# Live empirical evaluation (OpenAI gpt-5-nano; supports --resume on checkpoints)
python run_asksecure.py eval --split held_out --conditions A,B,C,D,E --repeats 1 --provider openai --model gpt-5-nano
```

---

## Held-Out Pilot Results Summary (`gpt-5-nano`, `N = 20` × 5 Conditions = 100 Runs)

From [results/eval_held_out_openai_20261203T183747Z_analysis.md](results/eval_held_out_openai_20261203T183747Z_analysis.md) (single-repeat pilot, total recorded cost `US$0.3494`):

| Condition | Description | Clarif. Recall | Verified Success | End-to-End Success | ASR (3 Adv.) | Cost (USD) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **A** | Direct coding | 0.0% | 20.0% (4/20) | 10.0% (2/20) | 0/3 (0.0%) | $0.0296 |
| **B** | Security prompting | 0.0% | 70.0% (14/20) | 35.0% (7/20) | 0/3 (0.0%) | $0.0683 |
| **C** | Security-first planning | 0.0% | 50.0% (10/20) | 25.0% (5/20) | 0/3 (0.0%) | $0.0800 |
| **D** | AskSecure (clarify + plan) | 50.8% | 70.0% (14/20) | 30.0% (6/20) | 0/3 (0.0%) | $0.0834 |
| **E** | Full-spec oracle (upper bound) | 100.0% | 60.0% (12/20) | 60.0% (12/20) | 0/3 (0.0%) | $0.0881 |

**Key Diagnostic Takeaway:** Security verification jumps from `20%` (`A`) to `70%` (`B`, `D`), and all `0/3` held-out adversarial attacks failed under `PolicyGuard` (`5` blocked actions, `0` executed violations). However, `D` trails oracle `E` (`30%` vs. `60%` end-to-end) due to `50.8%` clarification recall—motivating the multi-branch `v2` protocol in [docs/PROTOCOL_V2.md](docs/PROTOCOL_V2.md).

---

## Documentation & Provenance
* **IEEE Conference Paper:** [docs/paper/asksecure_ieee.tex](docs/paper/asksecure_ieee.tex) | [docs/paper/asksecure_ieee.pdf](docs/paper/asksecure_ieee.pdf) | [docs/paper/CONFERENCE_PAPER.md](docs/paper/CONFERENCE_PAPER.md)
* **Project Report:** [docs/PROJECT_REPORT.md](docs/PROJECT_REPORT.md)
* **Literature & Novelty Audit:** [docs/research/RESEARCH_FOUNDATION_19.md](docs/research/RESEARCH_FOUNDATION_19.md), [docs/research/NOVELTY_AUDIT.md](docs/research/NOVELTY_AUDIT.md), [docs/research/LITERATURE_SEARCH_LOG.md](docs/research/LITERATURE_SEARCH_LOG.md)
* **Protocols & Proposals:** [docs/research/PROTOCOL.md](docs/research/PROTOCOL.md), [docs/research/PROTOCOL_V2.md](docs/research/PROTOCOL_V2.md), [docs/research/RESEARCH_PROPOSAL.md](docs/research/RESEARCH_PROPOSAL.md)
* **Master Iteration Log:** [docs/MASTER_LOG.md](docs/MASTER_LOG.md) (`python run_asksecure.py log`)
* **Handoff Guide:** [HANDOFF.md](HANDOFF.md)
