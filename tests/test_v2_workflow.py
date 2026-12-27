"""Unit and dry-run integration tests for AskSecure v2 workflows (B, G, D2)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from asksecure.llm.client import LLMClient
from asksecure.v2.runner_v2 import ExperimentRunnerV2, load_v2_scenarios, paired_mcnemar
from asksecure.v2.simulator import simulate_user_answers
from asksecure.v2.workflow_v2 import WorkflowV2


class TestV2Workflows(unittest.TestCase):
    def test_branch_aware_simulator_requires_relevant_question(self) -> None:
        sc = next(s for s in load_v2_scenarios(split="dev") if not s.is_clear)
        qa_irrel, surf_irrel, _ = simulate_user_answers(sc, "branch_b", ["What color theme should the UI use?"])
        self.assertFalse(surf_irrel)
        self.assertNotIn("across all", next(iter(qa_irrel.values())).lower())

        qa_rel, surf_rel, interp_rel = simulate_user_answers(sc, "branch_b", [sc.decision.ambiguity_summary])
        self.assertTrue(surf_rel)
        self.assertTrue(interp_rel)
        self.assertEqual(next(iter(qa_rel.values())), sc.decision.valid_branches[1].answer_text)

    def test_workflow_v2_b_g_d2_dryrun_and_paired_stats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner = ExperimentRunnerV2(provider="dry-run", results_dir=Path(tmp))
            runner.workflow = WorkflowV2(llm=LLMClient(provider="dry-run"), workspace_base=Path(tmp) / "ws")
            results, summary, out_json = runner.run(
                split="dev",
                conditions=("B", "G", "D2"),
                repeats=1,
                record_master_log=False,
            )
            self.assertTrue(out_json.exists())
            self.assertEqual(summary["D2"]["conformance_rate"], 1.0)
            self.assertEqual(summary["D2"]["wrong_branch_rate"], 0.0)
            self.assertEqual(summary["D2"]["over_asked_clear_avg"], 0.0)
            self.assertLess(summary["B"]["conformance_rate"], 1.0)
            self.assertLess(summary["G"]["conformance_rate"], 1.0)
            mc = paired_mcnemar(results, "D2", "G")
            self.assertEqual(mc["pairs"], 10.0)
            self.assertGreater(mc["wins"], 0.0)

    def test_paired_mcnemar_supports_multiple_repeats(self) -> None:
        from asksecure.v2.schemas_v2 import RunResultV2, VerificationV2

        def _mk(cond: str, ok: bool) -> RunResultV2:
            v = VerificationV2(1, 1, 1, 1, 1 if ok else 0, 1, 0 if ok else 1, 1)
            return RunResultV2(
                run_id="r", timestamp="t", scenario_id="V2-01", branch_id="branch_b",
                condition=cond, provider="dry-run", model_name="m", is_dry_run=True,
                split="dev", archetype="team_visibility", is_clear=False,
                asked_questions=[], decision_surfaced=True, answer_interpreted=True,
                over_asked=0, verification=v, repair_cycles_used=0,
                prompt_tokens=0, completion_tokens=0, estimated_cost_usd=0.0, elapsed_sec=0.0,
            )

        results = [_mk("D2", True), _mk("D2", True), _mk("G", False), _mk("G", False)]
        mc = paired_mcnemar(results, "D2", "G")
        self.assertEqual(mc["pairs"], 2.0)
        self.assertEqual(mc["wins"], 2.0)
        self.assertEqual(mc["losses"], 0.0)

    def test_pricing_and_model_slug_isolation(self) -> None:
        from asksecure.llm.client import estimate_cost_usd
        self.assertGreater(estimate_cost_usd("gpt-5.4", 1000, 1000), estimate_cost_usd("gpt-5-nano", 1000, 1000))
        with tempfile.TemporaryDirectory() as tmp:
            runner = ExperimentRunnerV2(provider="dry-run", model="gpt-4.1-mini", results_dir=Path(tmp))
            results, _, out_json = runner.run(split="dev", conditions=("D2",), max_cost_usd=0.0, record_master_log=False)
            self.assertEqual(len(results), 0)
            self.assertIn("gpt-4.1-mini", out_json.name)


if __name__ == "__main__":
    unittest.main()
