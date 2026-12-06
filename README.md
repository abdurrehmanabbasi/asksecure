# AskSecure: Clarification-Driven, Security-First & Policy-Constrained Agentic Web Development

**AskSecure** converts incomplete natural-language web MVP requests into verified, security-aware **FastAPI + Jinja2 + SQLite** applications by:
1. Detecting security-critical ambiguities (record ownership, RBAC scopes, deadlines, file upload rules) before code generation.
2. Converting confirmed answers into **OWASP ASVS 5.0.0 / CWE-mapped** security specifications and tests.
3. Enforcing workspace, command, budget, and untrusted-data controls in a deterministic **Python Policy Layer**.
4. Running **independent verification** (`pytest` + `HTTPX`, AST checks, `Bandit`, `Semgrep`, `pip-audit`) with a **bounded 3-cycle repair loop**.
5. Evaluating Conditions **A–E** reproducibly on **`AskSecure-Bench v1.1`** (30 scenarios: `10 dev` / `20 held_out`).

---

## Quick Start

### 1. Environment Setup (Python 3.12+ recommended)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
```
Copy `.env.example` to `.env` and set `OPENAI_API_KEY` (default ultra-low-cost model: `gpt-5-nano`) and/or `OPENROUTER_API_KEY` (small/open-weight models: `openai/gpt-oss-20b`, `qwen/qwen-2.5-7b-instruct`).

### 2. Verify Dataset Integrity
```powershell
python scripts/validate_dataset.py
python -m asksecure validate-dataset
```

### 3. Exhibition Demos (CLI & Live Browser)
Run the side-by-side **Student Portal (`A01`)** + **Prompt-Injection Defense (`X02`)** demo:
```powershell
python -m asksecure demo --provider dry-run
```
Launch the live browser comparison server (`http://127.0.0.1:8765`):
```powershell
python -m asksecure serve-preview
```
Launch the full **Streamlit Exhibition & Research GUI**:
```powershell
streamlit run app.py
```

### 4. Interactive Build Mode
```powershell
python run_asksecure.py interactive --provider openai --model gpt-5-nano
```

### 5. Controlled Experiments (Conditions A–E)
Run pipeline dry-run verification:
```powershell
python run_asksecure.py eval --split held_out --conditions A,B,C,D,E --provider dry-run
```
Run real empirical evaluation on OpenAI (`gpt-5-nano`) and OpenRouter (`openai/gpt-oss-20b` / `qwen/qwen-2.5-7b-instruct`):
```powershell
python run_asksecure.py eval --split dev --conditions A,D --provider openai --model gpt-5-nano
python run_asksecure.py eval --split held_out --conditions A,B,C,D,E --repeats 1 --provider openai --model gpt-5-nano
python run_asksecure.py eval --split held_out --conditions A,B,C,D,E --repeats 1 --provider openrouter --model openai/gpt-oss-20b
```
The evaluator prints a progress line and saves a checkpoint after each completed scenario-condition run. If an evaluation is interrupted, resume the exact same settings by adding `--resume`:
```powershell
python run_asksecure.py eval --split held_out --conditions A,B,C,D,E --repeats 1 --provider openai --model gpt-5-nano --resume
```
The in-progress request at the moment of interruption is retried; previously completed runs are skipped. A request that timed out may already have incurred provider cost.

### 6. Master Research & Iteration Log
Every dataset update, refinement, and experiment is appended to `logs/master_log.jsonl` and rendered to [docs/MASTER_LOG.md](docs/MASTER_LOG.md):
```powershell
python -m asksecure log
```
