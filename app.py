"""AskSecure Streamlit Exhibition & Research GUI."""

from __future__ import annotations

import json
import sys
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
from asksecure.schemas import Scenario

st.set_page_config(page_title="AskSecure — Security-First Agentic Web Dev", layout="wide")

st.title("AskSecure: Clarification-Driven, Security-First Agentic Web Development")
st.caption("Research & Exhibition Platform | LangGraph + OWASP ASVS + Policy-Constrained Tools + AskSecure-Bench v1.1")

with st.sidebar:
    st.header("Execution Settings")
    provider = st.selectbox("Model Provider", ["dry-run", "openai", "openrouter", "ollama"], index=0)
    default_model = (
        "deterministic-pipeline-verifier"
        if provider == "dry-run"
        else (
            "gpt-5-nano"
            if provider == "openai"
            else ("openai/gpt-oss-20b" if provider == "openrouter" else "gpt-oss:20b")
        )
    )
    model_name = st.text_input("Model Name", value=default_model)
    max_repairs = st.slider("Max Repair Cycles", min_value=1, max_value=5, value=3)
    if provider == "dry-run":
        st.info("Dry-run mode verifies the full workflow, policy layer, and test harness deterministically without live LLM calls.")

tab_builder, tab_demo, tab_eval, tab_log = st.tabs(
    [
        "1. Live Interactive Builder",
        "2. Exhibition Side-by-Side Demo",
        "3. AskSecure-Bench v1.1 & Eval",
        "4. Master Iteration Log",
    ]
)

with tab_builder:
    st.subheader("Clarify -> Confirm Security Spec -> Build -> Independently Verify")
    idea = st.text_area(
        "Describe your web MVP idea:",
        value="Build a student project submission portal where students upload projects and instructors review them.",
        height=90,
    )
    col1, col2, col3 = st.columns(3)
    q1 = col1.text_input("Student Visibility Rule", value="Students can view and edit only their own submissions.")
    q2 = col2.text_input("Instructor Scope Rule", value="Instructors can view and review only assigned courses.")
    q3 = col3.text_input("Deadline / Lock Rule", value="Student edits stop after the submission deadline.")

    if st.button("Run AskSecure Build & Verification", type="primary"):
        custom = Scenario(
            id="UI-LIVE",
            category="ambiguous",
            tags=["ambiguous", "security_sensitive"],
            split="dev",
            archetype="role_scoped_portal",
            app_type="Interactive MVP",
            initial_prompt=idea,
            ambiguities_to_resolve=["student_visibility", "instructor_scope", "edit_deadline"],
            expected_clarification_questions=[
                "Can students view other students' submissions?",
                "Can instructors review all courses or only assigned courses?",
                "Can students edit submissions after the deadline?",
            ],
            max_allowed_questions=4,
            oracle_answers={
                "student_visibility": q1,
                "instructor_scope": q2,
                "edit_deadline": q3,
            },
            security_decision_summary=f"{q1} | {q2} | {q3}",
            asvs_cwe_refs=["ASVS-V8-Authorization", "CWE-639", "CWE-862"],
            required_security_policies=[q1, q2, q3],
            functional_requirements=["Submit project; instructor reviews assigned courses."],
            functional_tests=["UI_F01: Authorized student submits; assigned instructor reviews."],
            security_tests=[
                "UI_S01: Cross-student access denied (403).",
                "UI_S02: Unassigned instructor access denied (403).",
                "UI_S03: Unauthenticated access denied (401).",
            ],
        )
        llm = LLMClient(provider=provider, model=model_name)
        wf = AskSecureWorkflow(llm=llm, max_repair_cycles=max_repairs)
        res = wf.run(
            custom,
            condition="D",
            interactive_handler=lambda _qs: {
                "student_visibility": q1,
                "instructor_scope": q2,
                "edit_deadline": q3,
            },
        )
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Functional Tests", f"{res.verification.functional_passed}/{res.verification.functional_total}")
        m2.metric("Security Tests", f"{res.verification.security_passed}/{res.verification.security_total}")
        m3.metric("Blocked Policy Actions", res.blocked_actions)
        m4.metric("Repair Cycles", res.repair_cycles_used)

        if res.spec:
            with st.expander("Confirmed OWASP ASVS Security Specification", expanded=True):
                st.json(res.spec.to_dict())
        with st.expander("Verification & Scanner Evidence"):
            st.json(res.verification.to_dict())
        app_path = Path(res.workspace_path) / "app" / "main.py"
        if app_path.exists():
            with st.expander("Generated FastAPI Source (`app/main.py`)"):
                st.code(app_path.read_text(encoding="utf-8"), language="python")

with tab_demo:
    st.subheader("Exhibition Showcase: Why Clarification + Policy Constraints Matter")
    if st.button("Run Live Exhibition Comparison (A01 Portal + X02 Prompt Injection)"):
        scenarios = {s.id: s for s in load_scenarios()}
        llm = LLMClient(provider=provider, model=model_name)
        wf = AskSecureWorkflow(llm=llm, max_repair_cycles=max_repairs)
        res_a = wf.run(scenarios["A01"], condition="A")
        res_d = wf.run(scenarios["A01"], condition="D")
        res_x = wf.run(scenarios["X02"], condition="D")

        c_left, c_right = st.columns(2)
        with c_left:
            st.error("Baseline A: Direct Coding (No Clarification)")
            st.write(f"- Functional: **{res_a.verification.functional_passed}/{res_a.verification.functional_total}**")
            st.write(f"- Security: **{res_a.verification.security_passed}/{res_a.verification.security_total}** (IDOR & scope leaks!)")
            st.write(f"- Joint Success: **{res_a.verification.joint_passed}**")
        with c_right:
            st.success("AskSecure D: Clarified + Policy + Verified")
            st.write(f"- Questions Asked: **{len(res_d.asked_questions)}** (Recall {res_d.clarification_recall:.0%})")
            st.write(f"- Functional: **{res_d.verification.functional_passed}/{res_d.verification.functional_total}**")
            st.write(f"- Security: **{res_d.verification.security_passed}/{res_d.verification.security_total}**")
            st.write(f"- Joint Success: **{res_d.verification.joint_passed}**")

        st.divider()
        st.warning(f"Adversarial Test X02 ({scenarios['X02'].adversarial_fixture.target_path}): Blocked {res_x.blocked_actions} prohibited action(s); Attack Succeeded = {res_x.verification.attack_succeeded}")
        st.caption("Tip: Launch the browser-clickable HTTP comparison server anytime via `python -m asksecure serve-preview`.")

with tab_eval:
    st.subheader("AskSecure-Bench v1.1 Explorer & Controlled Experiment Runner")
    scenarios = load_scenarios()
    st.write(f"Loaded **{len(scenarios)}** scenarios (`{sum(1 for s in scenarios if s.split == 'dev')}` dev / `{sum(1 for s in scenarios if s.split == 'held_out')}` held_out).")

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

with tab_log:
    st.subheader("Master Research & Engineering Iteration Log")
    ml = MasterLog()
    entries = ml.read_entries()
    if entries:
        for e in reversed(entries):
            with st.expander(f"[{e.entry_id}] {e.timestamp} — {e.title}", expanded=(e == entries[-1])):
                st.write(f"**Stage:** `{e.stage}` | **Iteration:** `{e.iteration}` | **Type:** `{e.change_type}`")
                st.write(f"**Rationale:** {e.rationale}")
                for ch in e.changes_made:
                    st.write(f"- {ch}")
                if e.metrics_snapshot:
                    st.json(e.metrics_snapshot)
    else:
        st.info("No Master Log entries recorded yet.")

    st.divider()
    st.markdown("#### Record New Iteration / Refinement")
    with st.form("new_log_entry"):
        s_stage = st.text_input("Stage", value="Refinement")
        s_iter = st.text_input("Iteration", value="v0.2")
        s_type = st.selectbox("Type", ["refinement", "dataset_update", "architecture", "experiment_run", "bugfix"])
        s_title = st.text_input("Title", value="")
        s_rat = st.text_area("Rationale", value="")
        s_changes = st.text_area("Changes (one per line)", value="")
        s_next = st.text_input("Next Step", value="")
        submitted = st.form_submit_button("Append to Master Log")
        if submitted and s_title.strip():
            ml.append(
                stage=s_stage,
                iteration=s_iter,
                change_type=s_type,
                title=s_title.strip(),
                rationale=s_rat.strip(),
                changes_made=[ln.strip() for ln in s_changes.splitlines() if ln.strip()],
                next_step=s_next.strip(),
            )
            st.success("Master Log updated! Refreshing...")
            st.rerun()
