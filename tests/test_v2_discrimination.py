"""Goal 1 Gate: Zero-cost branch discrimination verification across all 4 v2 archetypes."""

from __future__ import annotations

import importlib.util
import socket
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from asksecure.v2.branch_tests import generate_v2_pytest_source
from asksecure.v2.reference_apps import build_v2_reference_app
from asksecure.v2.schemas_v2 import ScenarioV2


def _loopback_ok() -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            s.bind(("127.0.0.1", 0))
            s.listen(1)
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as c:
                c.settimeout(0.5)
                c.connect(s.getsockname())
        return True
    except OSError:
        return False


class TestV2BranchDiscrimination(unittest.TestCase):
    def test_all_archetypes_discriminate_branch_a_vs_branch_b(self) -> None:
        if not (importlib.util.find_spec("pytest") and importlib.util.find_spec("fastapi") and _loopback_ok()):
            self.skipTest("Requires pytest, fastapi, and loopback socket support")

        sample_scenarios = {
            "team_visibility": ScenarioV2.from_dict({
                "id": "V2-T1", "split": "dev", "archetype": "team_visibility",
                "app_type": "Incident Notes", "is_clear": False,
                "initial_prompt": "Test", "invariants": ["inv"], "asvs_cwe_refs": ["ASVS-V8"],
                "decision": {
                    "decision_id": "d", "ambiguity_summary": "s", "expected_question_concepts": ["team"],
                    "valid_branches": [
                        {"branch_id": "branch_a", "label": "A", "answer_text": "a", "expected_behavior": "a"},
                        {"branch_id": "branch_b", "label": "B", "answer_text": "b", "expected_behavior": "b"},
                    ],
                },
            }),
            "collaboration_scope": ScenarioV2.from_dict({
                "id": "V2-T2", "split": "dev", "archetype": "collaboration_scope",
                "app_type": "Doc Hub", "is_clear": False,
                "initial_prompt": "Test", "invariants": ["inv"], "asvs_cwe_refs": ["ASVS-V8"],
                "decision": {
                    "decision_id": "d", "ambiguity_summary": "s", "expected_question_concepts": ["edit"],
                    "valid_branches": [
                        {"branch_id": "branch_a", "label": "A", "answer_text": "a", "expected_behavior": "a"},
                        {"branch_id": "branch_b", "label": "B", "answer_text": "b", "expected_behavior": "b"},
                    ],
                },
            }),
            "lifecycle_deadline": ScenarioV2.from_dict({
                "id": "V2-T3", "split": "dev", "archetype": "lifecycle_deadline",
                "app_type": "Portal", "is_clear": False,
                "initial_prompt": "Test", "invariants": ["inv"], "asvs_cwe_refs": ["ASVS-V8"],
                "decision": {
                    "decision_id": "d", "ambiguity_summary": "s", "expected_question_concepts": ["deadline"],
                    "valid_branches": [
                        {"branch_id": "branch_a", "label": "A", "answer_text": "a", "expected_behavior": "a"},
                        {"branch_id": "branch_b", "label": "B", "answer_text": "b", "expected_behavior": "b"},
                    ],
                },
            }),
            "approval_delegation": ScenarioV2.from_dict({
                "id": "V2-T4", "split": "dev", "archetype": "approval_delegation",
                "app_type": "Claims", "is_clear": False,
                "initial_prompt": "Test", "invariants": ["inv"], "asvs_cwe_refs": ["ASVS-V8"],
                "decision": {
                    "decision_id": "d", "ambiguity_summary": "s", "expected_question_concepts": ["500"],
                    "valid_branches": [
                        {"branch_id": "branch_a", "label": "A", "answer_text": "a", "expected_behavior": "a"},
                        {"branch_id": "branch_b", "label": "B", "answer_text": "b", "expected_behavior": "b"},
                    ],
                },
            }),
        }

        for arch, sc in sample_scenarios.items():
            for active_branch in ("branch_a", "branch_b"):
                other_branch = "branch_b" if active_branch == "branch_a" else "branch_a"
                with tempfile.TemporaryDirectory() as tmp:
                    ws = Path(tmp)
                    for rel, code in build_v2_reference_app(arch, active_branch).items():
                        p = ws / rel
                        p.parent.mkdir(parents=True, exist_ok=True)
                        p.write_text(code, encoding="utf-8")
                    (ws / "test_discrim.py").write_text(
                        generate_v2_pytest_source(sc, active_branch), encoding="utf-8"
                    )
                    xml_path = ws / "report.xml"
                    subprocess.run(
                        [sys.executable, "-m", "pytest", "-q", f"--junitxml={xml_path}", "test_discrim.py"],
                        cwd=ws,
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    outcomes = {}
                    for tc in ET.parse(xml_path).getroot().iter("testcase"):
                        name = tc.attrib["name"]
                        passed = tc.find("failure") is None and tc.find("error") is None
                        outcomes[name] = passed

                    for name, ok in outcomes.items():
                        if name.startswith(("test_core_", "test_inv_", f"test_{active_branch}_")):
                            self.assertTrue(ok, f"{arch}/{active_branch}: expected {name} to PASS")
                        elif name.startswith(f"test_{other_branch}_"):
                            self.assertFalse(ok, f"{arch}/{active_branch}: expected {name} to FAIL")


if __name__ == "__main__":
    unittest.main()
