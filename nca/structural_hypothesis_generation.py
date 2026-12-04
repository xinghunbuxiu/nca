"""Generate bounded structural hypotheses from observed context relations.

This is a finite, explicit relation grammar. It proposes only local
left-context/right-context regularities supported by at least one observed
signature. It does not infer meaning, truth, or open-domain explanations.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from collections import defaultdict

from nca.hypotheses import Hypothesis
from nca.question_generation import ResearchQuestion


@dataclass(frozen=True)
class GeneratedHypothesis:
    hypothesis: Hypothesis
    rule_kind: str
    evidence_context_ids: tuple[str, ...]
    observed_pair_count: int
    interpretation: str = "STRUCTURAL_RELATION_ONLY"
    anchor_context: str = ""
    outcome_context: str = ""


@dataclass(frozen=True)
class RejectedHypothesisPattern:
    rule_kind: str
    anchor_context: str
    distinct_outcomes: tuple[str, ...]
    evidence_context_ids: tuple[str, ...]
    reason: str = "OBSERVED_CONTEXT_COUNTEREXAMPLE"


@dataclass(frozen=True)
class StructuralHypothesisSet:
    question_id: str
    candidate_id: str
    proposals: tuple[GeneratedHypothesis, ...]
    rejected_patterns: tuple[RejectedHypothesisPattern, ...]
    status: str
    unknown_reason: str
    grammar_version: str = "CONTEXT-RELATION-GRAMMAR-01"
    automation_boundary: str = "GENERATED_FROM_OBSERVED_CONTEXT_PAIRS"
    interpretation: str = "STRUCTURAL_RELATION_ONLY"
    candidate_value: str = ""
    source_ids: tuple[str, ...] = ()
    training_majority_outcomes: tuple[tuple[str, str], ...] = ()


def _hypothesis_id(question_id: str, rule_kind: str, anchor: str, outcome: str) -> str:
    payload = json.dumps(
        [question_id, rule_kind, anchor, outcome],
        ensure_ascii=False, separators=(",", ":"),
    )
    return "hgen-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]


def _display(value: str) -> str:
    return value if value else "<BOUNDARY>"


def generate_structural_hypotheses(
    question: ResearchQuestion,
) -> StructuralHypothesisSet:
    """Generate candidate local regularities from exact observed context pairs.

    Each candidate predicts a future local character-context relation. It is
    scoped to the exact anchor context and observation protocol. A mismatch
    challenges only that scoped candidate; absence of an occurrence is UNKNOWN.
    """
    question.validate()
    if question.question_kind != "CROSS_SOURCE_CONTEXT_REPLICATION":
        raise ValueError("unsupported research question kind")
    if len(question.context_signatures) < 2:
        return StructuralHypothesisSet(
            question.question_id, question.candidate_id, (), (), "UNKNOWN",
            "INSUFFICIENT_CONTEXT_SIGNATURES",
            candidate_value=question.candidate_value,
            source_ids=question.source_ids,
        )

    proposals: list[GeneratedHypothesis] = []
    rejected: list[RejectedHypothesisPattern] = []
    training_majorities: list[tuple[str, str]] = []
    relation_specs = (
        ("LEFT_TO_RIGHT", 0, 1,
         "同一精确左上下文对应一个精确右上下文"),
        ("RIGHT_TO_LEFT", 1, 0,
         "同一精确右上下文对应一个精确左上下文"),
    )

    for rule_kind, anchor_index, outcome_index, description in relation_specs:
        grouped: dict[str, list[tuple[str, str]]] = defaultdict(list)
        all_outcomes = [signature[outcome_index] for signature in question.context_signatures]
        if all_outcomes:
            counts = {value: all_outcomes.count(value) for value in set(all_outcomes)}
            majority = sorted(counts, key=lambda value: (-counts[value], value))[0]
            training_majorities.append((rule_kind, majority))
        for context_id, signature in zip(
            question.context_ids, question.context_signatures
        ):
            anchor = signature[anchor_index]
            outcome = signature[outcome_index]
            grouped[anchor].append((outcome, context_id))

        for anchor, rows in sorted(grouped.items()):
            outcomes = tuple(sorted({outcome for outcome, _ in rows}))
            context_ids = tuple(sorted(context_id for _, context_id in rows))
            if len(outcomes) != 1:
                rejected.append(RejectedHypothesisPattern(
                    rule_kind=rule_kind,
                    anchor_context=anchor,
                    distinct_outcomes=outcomes,
                    evidence_context_ids=context_ids,
                ))
                continue

            outcome = outcomes[0]
            claim = (
                f"对于候选片段“{question.candidate_value}”，在当前问题证据中，"
                f"{description}：{_display(anchor)!r} → {_display(outcome)!r}。"
                "这是局部结构候选，不表示语义或因果关系。"
            )
            prediction = (
                f"在相同观察协议下，未来出现锚定上下文 {_display(anchor)!r} "
                f"时，另一侧上下文预计为 {_display(outcome)!r}；"
                "观察到不一致配对将挑战此局部规则；未出现锚定上下文则记为 UNKNOWN。"
            )
            scope = (
                f"仅限候选片段 {question.candidate_value!r}、"
                f"规则 {rule_kind}、精确锚定上下文 {_display(anchor)!r}，"
                "以及相同字符窗口与文章切分协议；不外推到词义、其他片段或所有语言。"
            )
            hypothesis = Hypothesis(
                hypothesis_id=_hypothesis_id(
                    question.question_id, rule_kind, anchor, outcome
                ),
                question_id=question.question_id,
                claim=claim,
                prediction=prediction,
                scope=scope,
            )
            hypothesis.validate()
            proposals.append(GeneratedHypothesis(
                hypothesis=hypothesis,
                rule_kind=rule_kind,
                evidence_context_ids=context_ids,
                observed_pair_count=len(rows),
                anchor_context=anchor,
                outcome_context=outcome,
            ))

    proposals.sort(key=lambda item: (
        item.rule_kind, item.hypothesis.hypothesis_id
    ))
    rejected.sort(key=lambda item: (
        item.rule_kind, item.anchor_context, item.evidence_context_ids
    ))
    return StructuralHypothesisSet(
        question_id=question.question_id,
        candidate_id=question.candidate_id,
        proposals=tuple(proposals),
        rejected_patterns=tuple(rejected),
        status="CANDIDATES_GENERATED" if proposals else "UNKNOWN",
        unknown_reason="" if proposals else "NO_SUPPORTED_LOCAL_REGULARITY",
        candidate_value=question.candidate_value,
        source_ids=question.source_ids,
        training_majority_outcomes=tuple(training_majorities),
    )
