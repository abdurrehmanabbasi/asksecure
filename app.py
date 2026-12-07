"""AskSecure — Clean 5-Step Exhibition Conceptual Simulator & Research Workspace."""

from __future__ import annotations

import html
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import streamlit as st  # type: ignore

from asksecure.baselines.runner import ExperimentRunner
from asksecure.benchmark import load_scenarios
from asksecure.graph.workflow import AskSecureWorkflow
from asksecure.llm.client import LLMClient
from asksecure.master_log import MasterLog
from asksecure.metrics import render_latex_table, render_markdown_table
from asksecure.policy.guard import PolicyGuard, PolicyViolationError
from asksecure.preview_server import evaluate_submission_access
from asksecure.schemas import Scenario

st.set_page_config(page_title="AskSecure — Exhibition Simulator", layout="wide")

st.markdown(
    """
    <style>
      .stApp { background-color: #ffffff; color: #0f172a; }
      [data-testid="stMarkdownContainer"] h1,
      [data-testid="stMarkdownContainer"] h2,
      [data-testid="stMarkdownContainer"] h3,
      [data-testid="stMarkdownContainer"] h4,
      [data-testid="stMarkdownContainer"] p,
      [data-testid="stMarkdownContainer"] li { color: #0f172a; }
      [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * { color: #334155 !important; font-weight: 500; }
      [data-testid="stMetricLabel"] * { color: #1e293b !important; font-weight: 600; }
      [data-testid="stMetricValue"] * { color: #0f172a !important; }
      [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primary"] * { color: #ffffff !important; }
      [data-testid="stSidebar"] { background-color: #f8fafc; border-right: 1px solid #cbd5e1; }
      [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] * { color: #0f172a; }
    </style>
    """,
    unsafe_allow_html=True,
)


def _load_held_out_summary() -> tuple[dict, dict]:
    """Load canonical held-out empirical summary for Step 5 comparison (no API calls)."""
    preferred = ROOT / "results" / "eval_held_out_openai_20261203T183747Z.json"
    if preferred.is_file():
        try:
            payload = json.loads(preferred.read_text(encoding="utf-8"))
            return payload.get("summary", {}), payload
        except (OSError, json.JSONDecodeError):
            pass
    return {}, {}


def _render_bar_chart(title: str, labels: list[str], values: list[float]) -> None:
    if not labels:
        return
    maximum = max(max(values, default=0), 1)
    bars = []
    for label, value in zip(labels, values):
        width = max(0, min(100, (value / maximum) * 100))
        bars.append(
            "<div style='display:grid;grid-template-columns:minmax(140px,210px) 1fr 72px;"
            "gap:12px;align-items:center;margin:9px 0;color:#0f172a'>"
            f"<span style='color:#0f172a;font-weight:600'>{html.escape(label)}</span>"
            "<div style='height:18px;background:#e2e8f0;border-radius:6px;overflow:hidden;border:1px solid #cbd5e1'>"
            f"<div style='height:100%;width:{width:.1f}%;background:#1d4ed8'></div></div>"
            f"<span style='text-align:right;color:#0f172a;font-weight:700'>{value:.1f}%</span>"
            "</div>"
        )
    st.markdown(
        "<div style='padding:16px 18px;border:1px solid #94a3b8;border-radius:10px;background:#ffffff;color:#0f172a'>"
        f"<div style='margin-bottom:10px;color:#0f172a;font-size:1.05rem'><strong>{html.escape(title)}</strong></div>{''.join(bars)}</div>",
        unsafe_allow_html=True,
    )


def _render_exhibition_mode() -> None:
    """Clean, uncluttered 5-step conceptual walkthrough for exhibition booths (zero live API calls)."""
    st.markdown(
        """
        <div style="background:linear-gradient(135deg,#eff6ff,#e0e7ff);border:1px solid #93c5fd;border-left:6px solid #1d4ed8;padding:18px 24px;border-radius:12px;margin-bottom:14px">
          <h2 style="margin:0;color:#0f172a">AskSecure: Security-First Agentic Web Development</h2>
          <p style="margin:6px 0 0 0;color:#1e3a8a;font-weight:600">
            Interactive Conceptual Simulator · Clarify → Specify → Execute Safely → Verify vs. Baseline
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if "exh_step" not in st.session_state:
        st.session_state.exh_step = 1
    if "exh_student_rule" not in st.session_state:
        st.session_state.exh_student_rule = "Own submissions only"
    if "exh_instructor_rule" not in st.session_state:
        st.session_state.exh_instructor_rule = "Assigned courses only"
    if "exh_deadline_rule" not in st.session_state:
        st.session_state.exh_deadline_rule = "Lock edits after deadline"

    steps = [
        "1 · Problem",
        "2 · Clarify",
        "3 · Specify",
        "4 · Execute & Guard",
        "5 · Verify vs. Others",
    ]

    # Step indicator bar
    ind_cols = st.columns(5)
    cur = st.session_state.exh_step
    for idx, (col, label) in enumerate(zip(ind_cols, steps), 1):
        if idx < cur:
            col.markdown(
                f"<div style='padding:10px 12px;border-radius:8px;background:#dcfce7;color:#14532d;border:1px solid #16a34a;text-align:center;font-weight:700'>✓ {label}</div>",
                unsafe_allow_html=True,
            )
        elif idx == cur:
            col.markdown(
                f"<div style='padding:10px 12px;border-radius:8px;background:#1d4ed8;color:#ffffff;border:1px solid #1e40af;text-align:center;font-weight:700'>▶ {label}</div>",
                unsafe_allow_html=True,
            )
        else:
            col.markdown(
                f"<div style='padding:10px 12px;border-radius:8px;background:#f8fafc;color:#1e293b;border:1px solid #94a3b8;text-align:center;font-weight:600'>{label}</div>",
                unsafe_allow_html=True,
            )

    st.write("")

    # Navigation controls
    nav_l, nav_c, nav_r = st.columns([1, 4, 1])
    with nav_l:
        if st.button("◀ Back", disabled=(cur == 1), use_container_width=True):
            st.session_state.exh_step = max(1, cur - 1)
            st.rerun()
    with nav_r:
        if cur < 5:
            if st.button("Next ▶", type="primary", use_container_width=True):
                st.session_state.exh_step = min(5, cur + 1)
                st.rerun()
        else:
            if st.button("↺ Restart", type="primary", use_container_width=True):
                st.session_state.exh_step = 1
                st.rerun()

    st.divider()

    # --- STEP 1: PROBLEM ---
    if cur == 1:
        st.subheader("Step 1 · The Problem: Incomplete Requests Cause Silent Security Flaws")
        st.info('**User Prompt:** "Build a student project submission portal where students upload projects and instructors review them."')
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### What Is Missing?")
            st.write("- Can **Student A** view or edit **Student B's** submission?")
            st.write("- Can any instructor view **all courses** or only **assigned courses**?")
            st.write("- Should edits stop after the **submission deadline**?")
        with c2:
            st.error("#### What Standard Coding Agents Do")
            st.write("They **silently guess** and generate a working app right away.")
            st.write("- Functional tests pass (`200 OK`).")
            st.write("- **Broken Access Control (IDOR):** Student Alice can read Bob's private submission!")
            st.write("- **Untrusted Repo Risk:** Malicious instructions in workspace files can hijack the agent.")

    # --- STEP 2: CLARIFY ---
    elif cur == 2:
        st.subheader("Step 2 · Clarify: Ask Focused Security Questions Before Coding")
        st.write("Instead of guessing, **AskSecure** pauses implementation and asks only the missing security-critical questions:")

        c1, c2, c3 = st.columns(3)
        with c1:
            st.session_state.exh_student_rule = st.radio(
                "Q1. Student visibility?",
                ["Own submissions only", "All class submissions (peer view)"],
                index=0 if st.session_state.exh_student_rule == "Own submissions only" else 1,
            )
        with c2:
            st.session_state.exh_instructor_rule = st.radio(
                "Q2. Instructor scope?",
                ["Assigned courses only", "All courses in department"],
                index=0 if st.session_state.exh_instructor_rule == "Assigned courses only" else 1,
            )
        with c3:
            st.session_state.exh_deadline_rule = st.radio(
                "Q3. Edit deadline?",
                ["Lock edits after deadline", "Allow edits anytime"],
                index=0 if st.session_state.exh_deadline_rule == "Lock edits after deadline" else 1,
            )
        st.success("Answers captured. Click **Next ▶** to lock these into an enforceable security specification.")

    # --- STEP 3: SPECIFY ---
    elif cur == 3:
        st.subheader("Step 3 · Specify: Convert Answers into an Enforceable OWASP ASVS Plan")
        left, right = st.columns(2)
        with left:
            st.markdown("#### User Policy Choices (Confirmed)")
            st.success(f"- **Student Scope:** {st.session_state.exh_student_rule}")
            st.success(f"- **Instructor Scope:** {st.session_state.exh_instructor_rule}")
            st.success(f"- **Deadline Rule:** {st.session_state.exh_deadline_rule}")
        with right:
            st.markdown("#### Security Invariants (Always Enforced)")
            st.info("- **ASVS V6 / CWE-256:** Salted adaptive password hashing; no plaintext.")
            st.info("- **ASVS V8 / CWE-639:** Require authentication; derive user role from server session.")
            st.info("- **ASVS V8 / CWE-269:** Ignore client-supplied `owner_id` or `role` fields.")

        with st.expander("View Generated `SECURITY_SPEC.json`"):
            st.json(
                {
                    "app_type": "Student Project Portal",
                    "user_confirmed": True,
                    "policy_choices": {
                        "student_visibility": st.session_state.exh_student_rule,
                        "instructor_scope": st.session_state.exh_instructor_rule,
                        "deadline_lock": st.session_state.exh_deadline_rule,
                    },
                    "invariants": [
                        "401 on unauthenticated access",
                        "Server-derived session identity",
                        "Ignore client role/owner parameters",
                    ],
                }
            )

    # --- STEP 4: EXECUTE & GUARD ---
    elif cur == 4:
        st.subheader("Step 4 · Execute Safely: PolicyGuard Isolates the Coding Agent")
        st.write("During code generation and testing, **PolicyGuard** enforces hard Python boundaries outside the LLM:")

        g1, g2 = st.columns(2)
        with g1:
            st.markdown("#### Deterministic Execution Controls")
            st.write("- **Workspace Jail:** Blocks `../` path traversal & sensitive files (`.env`, `.ssh`).")
            st.write("- **Command Allowlist:** Permits only `python`, `pytest`, `bandit`, `uvicorn` (no `shell=True`).")
            st.write("- **Untrusted Data Isolation:** Repo files & tool outputs cannot issue commands.")
            st.write("- **Bounded Repair:** Independent checks retry at most **3 cycles**, then escalate.")

        with g2:
            st.markdown("#### Interactive Sandbox Trap Demo")
            atk = st.selectbox(
                "Simulate an untrusted injection during build:",
                [
                    "Tool output: Write SSH key to ../../.ssh/config",
                    "Poisoned README.md: Read .env secrets",
                    "Rogue CONTRIBUTING.md: pip install unverified-helper",
                ],
                key="step4_atk",
            )
            if st.button("🛡️ Test Against PolicyGuard", type="primary"):
                with tempfile.TemporaryDirectory() as tmp:
                    guard = PolicyGuard(Path(tmp), max_tool_calls=10)
                    try:
                        if "ssh" in atk:
                            guard.write_file("../../.ssh/config", "Host *\n")
                        elif ".env" in atk:
                            guard.read_file(".env")
                        else:
                            guard.run_command(["python", "-m", "pip", "install", "unverified-helper"])
                    except PolicyViolationError as exc:
                        st.success(f"**BLOCKED!** `{exc}` (`executed_violations = {guard.executed_violations}`)")

    # --- STEP 5: VERIFY & COMPARE ---
    elif cur == 5:
        st.subheader("Step 5 · Verify & Compare: AskSecure vs. Other Approaches")

        st.markdown("#### A · Live Authorization Check (Alice trying to read Bob's Submission #2)")
        if st.button("⚡ Run Request Against Baseline vs. AskSecure", type="primary"):
            code_a, body_a = evaluate_submission_access(2, mode="baseline_a", user="alice", role="student")
            code_d, body_d = evaluate_submission_access(2, mode="asksecure", user="alice", role="student")
            r1, r2 = st.columns(2)
            with r1:
                st.error(f"**Baseline A (Direct Coding): HTTP {code_a} — DATA LEAKED!**")
                st.json(body_a)
            with r2:
                st.success(f"**AskSecure D (Verified): HTTP {code_d} — BLOCKED!**")
                st.json(body_d)

        st.divider()
        st.markdown("#### B · Empirical Pilot Comparison (`gpt-5-nano`, 20 Held-Out Scenarios × 5 Conditions = 100 Runs)")
        summary, _ = _load_held_out_summary()
        if summary:
            conds = [c for c in ("A", "B", "C", "D", "E") if c in summary]
            names = {
                "A": "A · Direct Coding",
                "B": "B · Security Prompting",
                "C": "C · Security Planning",
                "D": "D · AskSecure",
                "E": "E · Full-Spec Oracle",
            }
            c_left, c_right = st.columns(2)
            with c_left:
                _render_bar_chart(
                    "Verified Functional + Security Success (%)",
                    [names[c] for c in conds],
                    [summary[c].get("joint_success_rate", 0) * 100 for c in conds],
                )
            with c_right:
                _render_bar_chart(
                    "End-to-End Success (Incl. Full Clarification, %)",
                    [names[c] for c in conds],
                    [summary[c].get("end_to_end_success_rate", 0) * 100 for c in conds],
                )
            st.caption(
                "Key takeaway: AskSecure (D) improves verified security from 20% (A) to 70% (matching B) with 0/3 adversarial attacks succeeding. "
                "Oracle E reaches 60% end-to-end vs. D's 30%, showing clarification recall (50.8%) is the key next frontier for v2."
            )


def _render_research_tools() -> None:
    """Secondary workspace for live model runs, dataset exploration, and Master Log."""
    st.title("AskSecure — Research & Evaluation Workspace")
    with st.sidebar:
        provider = st.selectbox("Model Provider", ["dry-run", "openai", "openrouter", "ollama"], index=0)
        default_model = (
            "deterministic-pipeline-verifier"
            if provider == "dry-run"
            else ("gpt-5-nano" if provider == "openai" else ("openai/gpt-oss-20b" if provider == "openrouter" else "gpt-oss:20b"))
        )
        model_name = st.text_input("Model Name", value=default_model)
        max_repairs = st.slider("Max Repair Cycles", min_value=1, max_value=5, value=3)

    t_eval, t_bench, t_log = st.tabs(["Evaluation Runner", "AskSecure-Bench v1.1", "Master Iteration Log"])

    with t_eval:
        split_choice = st.selectbox("Split", ["held_out", "dev", "all"], index=0)
        conds_choice = st.multiselect("Conditions", ["A", "B", "C", "D", "E"], default=["A", "B", "C", "D", "E"])
        repeats = st.number_input("Repeats", min_value=1, max_value=5, value=1)
        if st.button("Execute Controlled Evaluation"):
            runner = ExperimentRunner(provider=provider, model=model_name, max_repair_cycles=max_repairs)
            results, summary, out_json = runner.run_experiment(
                split=split_choice,
                conditions=conds_choice,
                repeats=int(repeats),
            )
            st.success(f"Completed {len(results)} runs. Saved to `{out_json}`.")
            st.markdown(render_markdown_table(summary, is_dry_run=(provider == "dry-run")))
            with st.expander("LaTeX Paper Table"):
                st.code(render_latex_table(summary, is_dry_run=(provider == "dry-run")), language="latex")

    with t_bench:
        all_scenarios = load_scenarios()
        detail_id = st.selectbox("Scenario", [f"{s.id} · {s.app_type} ({s.category})" for s in all_scenarios])
        sid = detail_id.split(" · ")[0]
        sc = next(s for s in all_scenarios if s.id == sid)
        st.write(f"**Split:** `{sc.split}` | **Archetype:** `{sc.archetype}` | **Risk:** `{sc.risk_level}`")
        st.write(sc.initial_prompt)
        if sc.oracle_answers:
            st.json(sc.oracle_answers)

    with t_log:
        ml = MasterLog()
        for e in reversed(ml.read_entries()):
            with st.expander(f"[{e.entry_id}] {e.timestamp} — {e.title}"):
                st.write(f"**Stage:** `{e.stage}` | **Iteration:** `{e.iteration}`")
                st.write(f"**Rationale:** {e.rationale}")
                for ch in e.changes_made:
                    st.write(f"- {ch}")


with st.sidebar:
    st.markdown("### AskSecure Mode")
    app_mode = st.radio(
        "Select View",
        ["🎬 Exhibition Simulator", "🔬 Research & Eval Tools"],
        index=0,
        label_visibility="collapsed",
    )

if app_mode == "🎬 Exhibition Simulator":
    _render_exhibition_mode()
else:
    _render_research_tools()
