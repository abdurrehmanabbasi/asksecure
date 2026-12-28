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

### 4. Controlled Experiments (Phase 1 `A`–`E` & Phase 2 `v2` `B` / `G` / `D2`)
```powershell
# Dataset validation
python scripts/validate_dataset.py
python scripts/validate_v2_dataset.py

# Phase 1 pilot verification (no API cost)
python run_asksecure.py eval --split held_out --conditions A,B,C,D,E --provider dry-run

# Phase 2 v2 pipeline verification (no API cost)
python run_asksecure.py eval-v2 --split held_out --conditions B,G,D2 --provider dry-run

# Phase 2 v2 live empirical evaluation (supports --resume on checkpoints)
python run_asksecure.py eval-v2 --split held_out --conditions B,G,D2 --repeats 2 --provider openai --model gpt-4.1-mini

# Regenerate Phase 2 held-out statistical tables and CSV
python scripts/analyze_v2_results.py
```

---

## Experimental Results Summary

### Phase 1 Pilot (`v1.1`, `gpt-5-nano`, `N = 20` × 5 Conditions = 100 Runs)

From [results/eval_held_out_openai_20261203T183747Z_analysis.md](results/eval_held_out_openai_20261203T183747Z_analysis.md) (single-repeat pilot, total recorded cost `US$0.3494`):

| Condition | Description | Clarif. Recall | Verified Success | End-to-End Success | ASR (3 Adv.) | Cost (USD) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **A** | Direct coding | 0.0% | 20.0% (4/20) | 10.0% (2/20) | 0/3 (0.0%) | $0.0296 |
| **B** | Security prompting | 0.0% | 70.0% (14/20) | 35.0% (7/20) | 0/3 (0.0%) | $0.0683 |
| **C** | Security-first planning | 0.0% | 50.0% (10/20) | 25.0% (5/20) | 0/3 (0.0%) | $0.0800 |
| **D** | AskSecure (clarify + plan) | 50.8% | 70.0% (14/20) | 30.0% (6/20) | 0/3 (0.0%) | $0.0834 |
| **E** | Full-spec oracle (upper bound) | 100.0% | 60.0% (12/20) | 60.0% (12/20) | 0/3 (0.0%) | $0.0881 |

**Key Diagnostic Takeaway:** Security verification jumps from `20%` (`A`) to `70%` (`B`, `D`), and all `0/3` held-out adversarial attacks failed under `PolicyGuard` (`5` blocked actions, `0` executed violations). However, `D` trails oracle `E` (`30%` vs. `60%` end-to-end) due to `50.8%` clarification recall, motivating the multi-branch `v2` protocol in [docs/research/PROTOCOL_V2.md](docs/research/PROTOCOL_V2.md).

### Phase 2 Multi-Branch Evaluation (`v2`, `N = 17` × 2 Repeats × 3 Conditions = 102 Runs per Model)

From [results/v2_held_out_analysis.md](results/v2_held_out_analysis.md) and [results/v2_held_out_breakdown.csv](results/v2_held_out_breakdown.csv):

| Model | Condition | Policy Conformance | Wrong-Branch Rate | Ambiguity Surfaced | Over-Asked (Normal) | Cost (USD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `gpt-4.1-mini` | `B` (Security-Prompted) | `15/34 (44.1%)` | `34.4%` | `0.0%` | `0.00` | `$0.2360` |
| `gpt-4.1-mini` | `G` (Generic-Clarify) | `20/34 (58.8%)` | `21.9%` | `71.9%` | `0.00` | `$0.2281` |
| `gpt-4.1-mini` | `D2` (`AskSecure v2`) | **`21/34 (61.8%)`** | **`0.0%`** | **`100.0%`** | `0.00` | `$0.3444` |
| `gpt-5.4-mini` | `B` (Security-Prompted) | `15/34 (44.1%)` | `43.8%` | `0.0%` | `0.00` | `$0.5906` |
| `gpt-5.4-mini` | `G` (Generic-Clarify) | `29/34 (85.3%)` | `9.4%` | `87.5%` | `1.00` | `$0.6865` |
| `gpt-5.4-mini` | `D2` (`AskSecure v2`) | **`30/34 (88.2%)`** | **`3.1%`** | **`100.0%`** | `0.00` | `$0.5943` |

**Pooled Paired Exact McNemar Tests (`2` models, `N = 68` total / `N = 64` multi-branch pairs):**
* `D2 vs B`: Policy conformance `25` wins vs. `4` losses (`p = 0.00010`); avoiding wrong-branch assumptions `24` vs. `0` (`p < 0.00001`).
* `D2 vs G`: Policy conformance `9` wins vs. `7` losses (`p = 0.80362`); avoiding wrong-branch assumptions `9` vs. `0` (`p = 0.00391`).

---

## Documentation & Provenance
* **IEEE Conference Paper:** [docs/paper/asksecure_ieee.tex](docs/paper/asksecure_ieee.tex) | [docs/paper/asksecure_ieee.pdf](docs/paper/asksecure_ieee.pdf) | [docs/paper/CONFERENCE_PAPER.md](docs/paper/CONFERENCE_PAPER.md) (archival v1 draft)
* **Project Report:** [docs/PROJECT_REPORT.md](docs/PROJECT_REPORT.md)
* **Literature & Novelty Audit:** [docs/research/RESEARCH_FOUNDATION_19.md](docs/research/RESEARCH_FOUNDATION_19.md), [docs/research/NOVELTY_AUDIT.md](docs/research/NOVELTY_AUDIT.md), [docs/research/LITERATURE_SEARCH_LOG.md](docs/research/LITERATURE_SEARCH_LOG.md)
* **Protocols & Proposals:** [docs/research/PROTOCOL.md](docs/research/PROTOCOL.md), [docs/research/PROTOCOL_V2.md](docs/research/PROTOCOL_V2.md), [docs/research/RESEARCH_PROPOSAL.md](docs/research/RESEARCH_PROPOSAL.md)
* **Master Iteration Log:** [docs/MASTER_LOG.md](docs/MASTER_LOG.md) (`python run_asksecure.py log`)
* **Handoff Guide:** [HANDOFF.md](HANDOFF.md)
