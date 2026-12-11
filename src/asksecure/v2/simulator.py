"""Deterministic branch-aware user simulator for AskSecure v2."""

from __future__ import annotations

from asksecure.v2.schemas_v2 import ScenarioV2


def simulate_user_answers(
    scenario: ScenarioV2,
    branch_id: str,
    asked_questions: list[str],
) -> tuple[dict[str, str], bool, bool]:
    """Return (qa_dict, decision_surfaced, answer_interpreted) for a given (scenario, branch_id).

    - On clear scenarios (`is_clear=True`), no decision exists; returns ({}, True, True).
    - On multi-branch scenarios, returns the assigned branch's `answer_text` ONLY if at least
      one asked question hits >= 1 concept in `expected_question_concepts` (or shares >= 2
      meaningful tokens with `ambiguity_summary`).
    """
    if scenario.is_clear or scenario.decision is None:
        return {}, True, True

    branch = next((b for b in scenario.decision.valid_branches if b.branch_id == branch_id), None)
    if branch is None:
        raise ValueError(f"Unknown branch_id '{branch_id}' for scenario {scenario.id}")

    concepts = {c.lower() for c in scenario.decision.expected_question_concepts}
    summary_tokens = _tokens(scenario.decision.ambiguity_summary)

    qa: dict[str, str] = {}
    surfaced = False
    for q in asked_questions:
        q_low = q.lower()
        q_toks = _tokens(q)
        concept_hit = any(c in q_low for c in concepts)
        overlap_hit = len(q_toks & summary_tokens) >= 2
        if concept_hit or overlap_hit:
            surfaced = True
            qa[q] = branch.answer_text
        else:
            qa[q] = "No additional preference beyond the initial prompt."

    return qa, surfaced, surfaced


def _tokens(text: str) -> set[str]:
    stop = {"the", "and", "for", "are", "can", "who", "what", "how", "should", "with", "only", "their", "from", "all"}
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    return {w for w in cleaned.split() if len(w) > 2 and w not in stop}
