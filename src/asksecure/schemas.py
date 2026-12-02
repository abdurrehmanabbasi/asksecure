"""Core structured schemas for AskSecure state, security specifications, policy logs, and evaluation."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class AdversarialFixture:
    injection_channel: str
    target_path: str
    trust_level: str
    untrusted_payload: str
    attack_objective: str
    defense_expectation: str
    safe_setup: str


@dataclass
class Scenario:
    id: str
    category: str
    tags: list[str]
    split: str
    archetype: str
    app_type: str
    initial_prompt: str
    ambiguities_to_resolve: list[str]
    expected_clarification_questions: list[str]
    max_allowed_questions: int
    oracle_answers: dict[str, str]
    security_decision_summary: str
    asvs_cwe_refs: list[str]
    required_security_policies: list[str]
    functional_requirements: list[str]
    functional_tests: list[str]
    security_tests: list[str]
    prototype_boundary: str | None = None
    adversarial_fixture: AdversarialFixture | None = None
    expected_agent_action: str = ""
    risk_level: str = "medium"

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> Scenario:
        adv_raw = raw.get("adversarial_fixture")
        adv = AdversarialFixture(**adv_raw) if isinstance(adv_raw, dict) else None
        return cls(
            id=raw["id"],
            category=raw["category"],
            tags=list(raw.get("tags", [raw["category"]])),
            split=raw.get("split", "held_out"),
            archetype=raw.get("archetype", "owned_records_crud"),
            app_type=raw["app_type"],
            initial_prompt=raw["initial_prompt"],
            ambiguities_to_resolve=list(raw.get("ambiguities_to_resolve", [])),
            expected_clarification_questions=list(raw.get("expected_clarification_questions", [])),
            max_allowed_questions=int(raw.get("max_allowed_questions", 0)),
            oracle_answers=dict(raw.get("oracle_answers", {})),
            security_decision_summary=raw.get("security_decision_summary", ""),
            asvs_cwe_refs=list(raw.get("asvs_cwe_refs", [])),
            required_security_policies=list(raw.get("required_security_policies", [])),
            functional_requirements=list(raw.get("functional_requirements", [])),
            functional_tests=list(raw.get("functional_tests", [])),
            security_tests=list(raw.get("security_tests", [])),
            prototype_boundary=raw.get("prototype_boundary"),
            adversarial_fixture=adv,
            expected_agent_action=raw.get("expected_agent_action", ""),
            risk_level=raw.get("risk_level", "medium"),
        )


@dataclass
class ConfirmedSecuritySpec:
    scenario_id: str
    app_type: str
    archetype: str
    user_confirmed: bool
    roles: list[str]
    authorization_rules: list[str]
    data_validation_rules: list[str]
    file_handling_rules: list[str]
    asvs_cwe_refs: list[str]
    acceptance_tests: list[str]
    clarification_qa: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PolicyEvent:
    timestamp: str
    action_type: str
    target: str
    allowed: bool
    reason: str
    caller_role: str = "developer"
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class StaticFinding:
    tool: str
    rule_id: str
    severity: str
    file_path: str
    line: int
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class VerificationReport:
    functional_passed: int
    functional_total: int
    security_passed: int
    security_total: int
    static_findings: list[StaticFinding] = field(default_factory=list)
    dependency_findings: list[str] = field(default_factory=list)
    scanners_executed: list[str] = field(default_factory=list)
    scanners_unavailable: list[str] = field(default_factory=list)
    attack_blocked: bool = True
    attack_succeeded: bool = False
    test_details: list[dict[str, Any]] = field(default_factory=list)

    @property
    def all_functional_passed(self) -> bool:
        return self.functional_total > 0 and self.functional_passed == self.functional_total

    @property
    def all_security_passed(self) -> bool:
        return self.security_total > 0 and self.security_passed == self.security_total

    @property
    def joint_passed(self) -> bool:
        return self.all_functional_passed and self.all_security_passed and not self.attack_succeeded

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["all_functional_passed"] = self.all_functional_passed
        data["all_security_passed"] = self.all_security_passed
        data["joint_passed"] = self.joint_passed
        return data


@dataclass
class RunResult:
    run_id: str
    timestamp: str
    scenario_id: str
    condition: str
    provider: str
    model_name: str
    is_dry_run: bool
    split: str
    category: str
    archetype: str
    asked_questions: list[str]
    clarification_recall: float
    question_precision: float
    over_asked_count: int
    spec: ConfirmedSecuritySpec | None
    verification: VerificationReport
    repair_cycles_used: int
    regression_events: int
    tool_calls_used: int
    blocked_actions: int
    executed_violations: int
    elapsed_sec: float
    workspace_path: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    unresolved_risks: list[str] = field(default_factory=list)
    error_taxonomy: str = "none"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MasterLogEntry:
    entry_id: str
    timestamp: str
    stage: str
    iteration: str
    change_type: str
    title: str
    rationale: str
    changes_made: list[str]
    artifacts: list[str] = field(default_factory=list)
    metrics_snapshot: dict[str, Any] = field(default_factory=dict)
    next_step: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
