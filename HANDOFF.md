# Project Handoff Guide (Post-Phase 2 `v2` Evaluation)

This file tracks repository status, preserved research assets, manual manuscript editing instructions, and the future `v3` research roadmap.

## 1. Current Repository Status

* **Active Branch:** `v2-experiment`
* **Completed Phases:**
  * **Phase 1 (`v1.1` Pilot):** `100` held-out runs on `gpt-5-nano` across Conditions `A`–`E` (`results/eval_held_out_openai_20261202T175215Z.json`).
  * **Phase 2 (`v2` Multi-Branch Protocol):**
    * Leak-free `dev` calibration (`30` runs each on `gpt-4.1-mini` and `gpt-5.4-mini`).
    * Frozen `held_out` evaluation (`102` runs each on `gpt-4.1-mini` and `gpt-5.4-mini` across Conditions `B`, `G`, `D2`, `N = 17` scenarios x `2` repeats):
      * `gpt-4.1-mini`: [results/eval_v2_held_out_openai_gpt-4.1-mini_20261226T222017Z.json](results/eval_v2_held_out_openai_gpt-4.1-mini_20261226T222017Z.json) (`$0.8085`)
      * `gpt-5.4-mini`: [results/eval_v2_held_out_openai_gpt-5.4-mini_20261226T212919Z.json](results/eval_v2_held_out_openai_gpt-5.4-mini_20261226T212919Z.json) (`$1.8714`)
    * Paired exact McNemar analysis and per-archetype breakdowns:
      * [results/v2_held_out_analysis.md](results/v2_held_out_analysis.md)
      * [results/v2_held_out_breakdown.csv](results/v2_held_out_breakdown.csv)
      * Generator script: [scripts/analyze_v2_results.py](scripts/analyze_v2_results.py)
  * **Gate A Literature Audit:** 3-Construct Comparison Matrix verified against primary author PDFs/repositories in [docs/research/LITERATURE_SEARCH_LOG.md](docs/research/LITERATURE_SEARCH_LOG.md).
  * **IEEE Manuscript (8 Pages):** Full two-column paper covering Phase 1 (`v1.1`) and Phase 2 (`v2`) in [docs/paper/asksecure_ieee.tex](docs/paper/asksecure_ieee.tex) and [docs/paper/asksecure_ieee.pdf](docs/paper/asksecure_ieee.pdf).

## 2. Preserved Files & Repository Hygiene

* **Kept Untracked / Ignored (Local Only):**
  * `workspaces/` and `workspaces_v2/` (generated FastAPI workspace directories). Removed from Git tracking; local copies remain on disk unless deleted manually.
  * `tmp/` (temporary inspection renders).
  * `*.checkpoint.json` and `*.checkpoint.jsonl` files (removed once final result JSONs were written).
* **Preserved in Git for Reproducibility & Future `v3` Work:**
  * All final Phase 1 and Phase 2 experiment JSONs in `results/` (plus archived earlier `dev` runs in `results/archive_dev/`).
  * All statistical summaries (`results/v2_held_out_analysis.md`, `results/v2_held_out_breakdown.csv`, `results/comparison_latest.md`).
  * Master logs (`logs/master_log.jsonl`, `docs/MASTER_LOG.md`) and research design docs (`docs/research/*`).
  * Exhibition assets (`docs/exhibition/*`) and presentation files.

## 3. Manual Paper Editing & PDF Recompilation

If you edit [docs/paper/asksecure_ieee.tex](docs/paper/asksecure_ieee.tex) manually, recompile the IEEE PDF cleanly using MiKTeX (`pdflatex` + `bibtex` twice or `pdflatex` 3x):

```powershell
Set-Location "docs/paper"
pdflatex -interaction=nonstopmode asksecure_ieee.tex
pdflatex -interaction=nonstopmode asksecure_ieee.tex
```

Verify zero overfull `\hbox` warnings and zero undefined references in the console summary before pushing. Do not commit generated `.aux`, `.log`, or `.out` files (already listed in `.gitignore`).

## 4. Verification Commands (Zero API Cost)

Run before any release or future modification:

```powershell
.venv\Scripts\python.exe scripts/validate_dataset.py
.venv\Scripts\python.exe scripts/validate_v2_dataset.py
.venv\Scripts\python.exe scripts/analyze_v2_results.py
.venv\Scripts\python.exe -m pytest tests/test_policy_guard.py tests/test_v2_workflow.py -k "not test_workflow_v2_b_g_d2_dryrun_and_paired_stats" -v
```

## 5. Future `v3` Research Roadmap

Recommended extensions if scaling AskSecure toward a larger venue submission (`v3`):

1. **Scale Benchmark (`>= 40` Double-Annotated Scenarios):** Expand beyond the `17` held-out scenarios in `v2` with dual human annotation and inter-annotator agreement (`Cohen's kappa`) on ambiguity keys and branch test specifications.
2. **Increase Repeat Budget (`>= 3` Repeats per Scenario-Condition):** Improve statistical power on end-to-end conformance (`D2` vs `G` was `9/7` discordant pairs, `p = 0.8036` at `2` repeats across `2` models).
3. **Open-Weight & Cross-Family Evaluation:** Evaluate open-weight coding models alongside frontier API models to remove single-vendor variance.
4. **Human-in-the-Loop User Study:** Replace the simulated persona oracle with real developers answering clarification questions and measure time-to-verify, annoyance, and trust.
5. **Adversarial & Multi-Stack Generalization:** Expand beyond FastAPI/SQLite/Jinja2 to Next.js/Express/Prisma and add dynamic runtime exploit fuzzing against deployed containers.
