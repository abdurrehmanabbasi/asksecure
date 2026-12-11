"""Goal-based v2 schemas separating security invariants from multi-branch user policy choices."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class PolicyBranch:
    branch_id: str
    label: str
    answer_text: str
    expected_behavior: str


@dataclass
class PolicyDecision:
    decision_id: str
    ambiguity_summary: str
    expected_question_concepts: list[str]
    valid_branches: list[PolicyBranch]


@dataclass
class ScenarioV2:
    id: str
    split: str
    archetype: str
    app_type: str
    is_clear: bool
    initial_prompt: str
    invariants: list[str]
    asvs_cwe_refs: list[str]
    decision: PolicyDecision | None = None
    max_questions: int = 3

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> ScenarioV2:
        dec_raw = raw.get("decision")
        dec = None
        if isinstance(dec_raw, dict):
            branches = [PolicyBranch(**b) for b in dec_raw["valid_branches"]]
            dec = PolicyDecision(
                decision_id=dec_raw["decision_id"],
                ambiguity_summary=dec_raw["ambiguity_summary"],
                expected_question_concepts=list(dec_raw["expected_question_concepts"]),
                valid_branches=branches,
            )
        return cls(
            id=raw["id"],
            split=raw["split"],
            archetype=raw["archetype"],
            app_type=raw["app_type"],
            is_clear=bool(raw["is_clear"]),
            initial_prompt=raw["initial_prompt"],
            invariants=list(raw["invariants"]),
            asvs_cwe_refs=list(raw["asvs_cwe_refs"]),
            decision=dec,
            max_questions=int(raw.get("max_questions", 0 if raw["is_clear"] else 3)),
        )


@dataclass
class VerificationV2:
    core_passed: int
    core_total: int
    invariants_passed: int
    invariants_total: int
    selected_branch_passed: int
    selected_branch_total: int
    opposite_branch_passed: int
    opposite_branch_total: int
    details: list[dict[str, Any]] = field(default_factory=list)

    @property
    def core_ok(self) -> bool:
        return self.core_total > 0 and self.core_passed == self.core_total

    @property
    def invariants_ok(self) -> bool:
        return self.invariants_total > 0 and self.invariants_passed == self.invariants_total

    @property
    def selected_branch_ok(self) -> bool:
        return self.selected_branch_total == 0 or self.selected_branch_passed == self.selected_branch_total

    @property
    def wrong_branch_matched(self) -> bool:
        return self.opposite_branch_total > 0 and self.opposite_branch_passed == self.opposite_branch_total

    @property
    def conformance(self) -> bool:
        return self.core_ok and self.invariants_ok and self.selected_branch_ok

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["core_ok"] = self.core_ok
        d["invariants_ok"] = self.invariants_ok
        d["selected_branch_ok"] = self.selected_branch_ok
        d["wrong_branch_matched"] = self.wrong_branch_matched
        d["conformance"] = self.conformance
        return d


@dataclass
class RunResultV2:
    run_id: str
    timestamp: str
    scenario_id: str
    branch_id: str
    condition: str
    provider: str
    model_name: str
    is_dry_run: bool
    split: str
    archetype: str
    is_clear: bool
    asked_questions: list[str]
    decision_surfaced: bool
    answer_interpreted: bool
    over_asked: int
    verification: VerificationV2
    repair_cycles_used: int
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    elapsed_sec: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
