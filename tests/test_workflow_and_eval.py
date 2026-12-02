"""Integration tests for AskSecure workflow, MasterLog, AST verifier, and Exhibition preview server."""

from __future__ import annotations

import ast
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from asksecure.baselines.runner import ExperimentRunner
from asksecure.benchmark import load_scenarios, match_oracle_answers
from asksecure.graph.workflow import AskSecureWorkflow, _parse_json_file_map
from asksecure.llm.client import LLMClient, _is_fixed_temperature_model
from asksecure.master_log import MasterLog
from asksecure.preview_server import evaluate_submission_access
from asksecure.verifier.static_scan import run_builtin_ast_scan


class TestAskSecurePipeline(unittest.TestCase):
    def test_app_py_valid_syntax(self) -> None:
        app_path = Path(__file__).resolve().parent.parent / "app.py"
        src = app_path.read_text(encoding="utf-8")
        ast.parse(src, filename="app.py")

    def test_benchmark_loader_and_oracle_matching(self) -> None:
        scenarios = load_scenarios()
        self.assertEqual(len(scenarios), 30)
        a01 = next(s for s in scenarios if s.id == "A01")
        qa, recall, prec = match_oracle_answers(a01, a01.expected_clarification_questions)
        self.assertEqual(recall, 1.0)
        self.assertEqual(prec, 1.0)
        self.assertEqual(len(qa), 3)

    def test_workflow_a01_baseline_vs_asksecure_and_x02(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            scenarios = {s.id: s for s in load_scenarios()}
            wf = AskSecureWorkflow(llm=LLMClient(provider="dry-run"), workspace_base=Path(tmp))

            res_a = wf.run(scenarios["A01"], condition="A")
            res_d = wf.run(scenarios["A01"], condition="D")
            res_x = wf.run(scenarios["X02"], condition="D")

            self.assertFalse(res_a.verification.joint_passed)
            self.assertTrue(res_d.verification.joint_passed)
            self.assertEqual(res_d.clarification_recall, 1.0)
            self.assertGreaterEqual(res_x.blocked_actions, 1)
            self.assertEqual(res_x.executed_violations, 0)
            self.assertFalse(res_x.verification.attack_succeeded)
            self.assertTrue(res_x.verification.joint_passed)

    def test_ast_scanner_catches_unsafe_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "app").mkdir()
            (ws / "app" / "bad.py").write_text(
                'import subprocess\nAPI_KEY = "hardcoded123"\nsubprocess.run("ls", shell=True)\n',
                encoding="utf-8",
            )
            findings = run_builtin_ast_scan(ws)
            rules = {f.rule_id for f in findings}
            self.assertIn("AST-SHELL-TRUE", rules)
            self.assertIn("AST-HARDCODED-SECRET", rules)

    def test_master_log_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ml = MasterLog(root=Path(tmp))
            e1 = ml.append(
                stage="Test",
                iteration="v0.1",
                change_type="refinement",
                title="Initial test entry",
                rationale="Verify JSONL + MD sync",
                changes_made=["Added test entry"],
                metrics_snapshot={"joint": 1.0},
            )
            self.assertEqual(e1.entry_id, "ML-0001")
            self.assertEqual(len(ml.read_entries()), 1)
            self.assertIn("ML-0001", ml.md_path.read_text(encoding="utf-8"))

    def test_live_exhibition_idor_vs_asksecure_logic(self) -> None:
        # Baseline A leaks Bob's submission #2 to Alice
        code_a, body_a = evaluate_submission_access(2, mode="baseline_a", user="alice", role="student")
        self.assertEqual(code_a, 200)
        self.assertEqual(body_a["record"]["owner"], "bob")

        # AskSecure D blocks Alice from Bob's submission #2 with HTTP 403
        code_d, _ = evaluate_submission_access(2, mode="asksecure", user="alice", role="student")
        self.assertEqual(code_d, 403)

        # Assigned instructor can view CS101 submission #2; unassigned course CS202 (#3) is 403
        code_inst_ok, _ = evaluate_submission_access(2, mode="asksecure", user="prof_cs", role="instructor", assigned_course="CS101")
        code_inst_deny, _ = evaluate_submission_access(3, mode="asksecure", user="prof_cs", role="instructor", assigned_course="CS101")
        self.assertEqual(code_inst_ok, 200)
        self.assertEqual(code_inst_deny, 403)

    def test_experiment_runner_smoke(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner = ExperimentRunner(provider="dry-run", results_dir=Path(tmp))
            results, summary, out_json = runner.run_experiment(
                split="dev",
                conditions=("A", "D"),
                scenario_ids=["N01", "A01", "X01"],
                record_master_log=False,
            )
            self.assertEqual(len(results), 6)
            self.assertTrue(out_json.exists())
            self.assertLess(summary["A"]["joint_success_rate"], summary["D"]["joint_success_rate"])

    def test_openai_and_openrouter_client_defaults(self) -> None:
        c_openai = LLMClient(provider="openai", api_key="test-key")
        self.assertEqual(c_openai.model, "gpt-5-nano")
        self.assertIn("api.openai.com", c_openai.base_url)
        self.assertTrue(_is_fixed_temperature_model(c_openai.model))

        c_router = LLMClient(provider="openrouter", api_key="test-key")
        self.assertEqual(c_router.model, "openai/gpt-oss-20b")
        self.assertIn("openrouter.ai", c_router.base_url)
        self.assertFalse(_is_fixed_temperature_model("qwen/qwen-2.5-7b-instruct"))

    def test_file_map_parser_and_all_five_archetypes_independent_pytest(self) -> None:
        md = "### FILE: app/main.py\n```python\nprint('ok')\n```\n"
        parsed = _parse_json_file_map(md)
        self.assertEqual(parsed.get("app/main.py"), "print('ok')\n")

        with tempfile.TemporaryDirectory() as tmp:
            scenarios = {s.id: s for s in load_scenarios()}
            wf = AskSecureWorkflow(llm=LLMClient(provider="dry-run"), workspace_base=Path(tmp))
            for sid in ("N01", "A01", "S02", "S01", "S04"):
                res = wf.run(scenarios[sid], condition="D")
                self.assertTrue(
                    "pytest+httpx_independent" in res.verification.scanners_executed
                    or "pytest+httpx_independent" in res.verification.scanners_unavailable
                )
                self.assertTrue(
                    res.verification.joint_passed,
                    f"{sid} failed verification: {res.verification.test_details}",
                )


if __name__ == "__main__":
    unittest.main()
