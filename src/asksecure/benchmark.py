"""Loader and oracle-matching utilities for AskSecure-Bench v1.1."""

from __future__ import annotations

import json
from pathlib import Path

from asksecure.schemas import Scenario

DEFAULT_BENCHMARK_PATH = Path("data") / "asksecure_bench_v1.1.json"


def load_scenarios(
    path: Path | None = None,
    *,
    split: str | None = None,
    category: str | None = None,
    ids: list[str] | None = None,
) -> list[Scenario]:
    target = path or (Path.cwd() / DEFAULT_BENCHMARK_PATH)
    raw = json.loads(target.read_text(encoding="utf-8"))
    items = [Scenario.from_dict(s) for s in raw["scenarios"]]
    if split and split != "all":
        items = [s for s in items if s.split == split]
    if category and category != "all":
        items = [s for s in items if s.category == category]
    if ids:
        wanted = set(ids)
        available = {s.id for s in items}
        missing = sorted(wanted - available)
        if missing:
            raise ValueError(
                f"Scenario ID(s) not available in split={split!r}, category={category!r}: {', '.join(missing)}"
            )
        items = [s for s in items if s.id in wanted]
    return items


def match_oracle_answers(scenario: Scenario, asked_questions: list[str]) -> tuple[dict[str, str], float, float]:
    """Match asked clarification questions to scenario ambiguities using keyword/semantic overlap.

    Returns (matched_qa_dict, recall, precision).
    """
    if not scenario.ambiguities_to_resolve:
        precision = 1.0 if not asked_questions else 0.0
        return {}, 1.0, precision

    candidates: list[tuple[float, int, str, tuple[str, ...]]] = []
    for question_index, q in enumerate(asked_questions):
        q_tokens = set(_tokenize(q))
        signature = tuple(sorted(q_tokens))
        for key, exp_q in zip(scenario.ambiguities_to_resolve, scenario.expected_clarification_questions):
            ref_tokens = set(_tokenize(key.replace("_", " ") + " " + exp_q))
            if not ref_tokens:
                continue
            overlap = len(q_tokens & ref_tokens) / max(len(q_tokens | ref_tokens), 1)
            # Also reward direct recall of reference terms
            ref_recall = len(q_tokens & ref_tokens) / max(len(ref_tokens), 1)
            score = max(overlap, ref_recall)
            if score >= 0.18:
                candidates.append((score, question_index, key, signature))

    # One asked question can match only one ambiguity and vice versa.
    matched_keys: set[str] = set()
    matched_questions: set[int] = set()
    matched_signatures: set[tuple[str, ...]] = set()
    for _score, question_index, key, signature in sorted(candidates, reverse=True):
        if question_index not in matched_questions and signature not in matched_signatures and key not in matched_keys:
            matched_questions.add(question_index)
            matched_signatures.add(signature)
            matched_keys.add(key)

    qa = {k: scenario.oracle_answers[k] for k in scenario.ambiguities_to_resolve if k in matched_keys}
    recall = len(matched_keys) / len(scenario.ambiguities_to_resolve)
    precision = len(matched_questions) / len(asked_questions) if asked_questions else 0.0
    return qa, round(recall, 4), round(precision, 4)


def _tokenize(text: str) -> list[str]:
    stop = {"can", "the", "and", "for", "are", "who", "what", "how", "should", "with", "only", "their", "clarify", "must", "is", "to", "a", "an", "or", "in", "of", "by"}
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    return [t for t in cleaned.split() if len(t) > 2 and t not in stop]
