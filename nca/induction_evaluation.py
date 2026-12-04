"""Transparent held-out diagnostics for bounded induced rule sets."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from nca.induction import InducedRule


@dataclass(frozen=True)
class EvaluationCase:
    input_value: int
    expected_output: str

    def validate(self) -> None:
        if type(self.input_value) is not int:
            raise ValueError("input_value must be an integer")
        if not isinstance(self.expected_output, str) or not self.expected_output.strip():
            raise ValueError("expected_output must be a non-empty string")


@dataclass(frozen=True)
class CaseAssessment:
    input_value: int
    expected_output: str
    predictions: tuple[tuple[str, str | None], ...]
    covered_rule_count: int
    correct_rule_count: int


@dataclass(frozen=True)
class RuleSetEvaluation:
    candidate_count: int
    case_count: int
    total_rule_predictions: int
    covered_rule_predictions: int
    correct_rule_predictions: int
    coverage: float
    accuracy_when_covered: float
    cases: tuple[CaseAssessment, ...]


def evaluate_rule_set(
    rules: Iterable[InducedRule],
    cases: Iterable[EvaluationCase],
) -> RuleSetEvaluation:
    """Measure prediction coverage and correctness without changing candidate state."""
    rule_rows = tuple(rules)
    case_rows = tuple(cases)
    if len({rule.rule_id for rule in rule_rows}) != len(rule_rows):
        raise ValueError("rule IDs must be unique")
    for case in case_rows:
        case.validate()

    assessments = []
    total = len(rule_rows) * len(case_rows)
    covered_total = 0
    correct_total = 0
    for case in case_rows:
        predictions = tuple(
            (rule.rule_id, rule.predict(case.input_value)) for rule in rule_rows
        )
        covered = sum(value is not None for _, value in predictions)
        correct = sum(value == case.expected_output for _, value in predictions)
        covered_total += covered
        correct_total += correct
        assessments.append(CaseAssessment(
            input_value=case.input_value,
            expected_output=case.expected_output,
            predictions=predictions,
            covered_rule_count=covered,
            correct_rule_count=correct,
        ))
    return RuleSetEvaluation(
        candidate_count=len(rule_rows),
        case_count=len(case_rows),
        total_rule_predictions=total,
        covered_rule_predictions=covered_total,
        correct_rule_predictions=correct_total,
        coverage=(covered_total / total) if total else 0.0,
        accuracy_when_covered=(correct_total / covered_total) if covered_total else 0.0,
        cases=tuple(assessments),
    )
