"""Bounded induction of candidate numeric input/output rules from observations.

The learner sees only training examples. Its hypothesis language is explicit:
modulo residue maps and one-cut threshold maps. This is a narrow induction
experiment, not open-ended rule discovery or a secure execution sandbox.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from nca.active_testing import TestProposal


@dataclass(frozen=True)
class InputOutputExample:
    input_value: int
    output_value: str

    def validate(self) -> None:
        if type(self.input_value) is not int:
            raise ValueError("input_value must be an integer")
        if not isinstance(self.output_value, str) or not self.output_value.strip():
            raise ValueError("output_value must be a non-empty string")


@dataclass(frozen=True)
class InducedRule:
    rule_id: str
    family: str
    parameters: tuple[int, ...]
    output_map: tuple[tuple[int, str], ...]
    training_example_count: int

    def predict(self, value: int) -> str | None:
        if type(value) is not int:
            raise ValueError("prediction input must be an integer")
        if self.family == "modulo":
            key = value % self.parameters[0]
        elif self.family == "threshold":
            key = int(value > self.parameters[0])
        else:
            raise ValueError("unsupported rule family")
        return dict(self.output_map).get(key)


def induce_candidate_rules(
    examples: Iterable[InputOutputExample],
    *,
    max_modulus: int = 6,
) -> tuple[InducedRule, ...]:
    """Enumerate all fitting modulo and single-threshold rules in this grammar."""
    rows = tuple(examples)
    if not rows:
        raise ValueError("at least one training example is required")
    if type(max_modulus) is not int or max_modulus < 2:
        raise ValueError("max_modulus must be an integer >= 2")
    for row in rows:
        row.validate()
    if len({row.input_value for row in rows}) != len(rows):
        raise ValueError("training inputs must be unique")

    rules: list[InducedRule] = []
    for modulus in range(2, max_modulus + 1):
        mapping: dict[int, str] = {}
        conflict = False
        for row in rows:
            residue = row.input_value % modulus
            previous = mapping.get(residue)
            if previous is not None and previous != row.output_value:
                conflict = True
                break
            mapping[residue] = row.output_value
        if not conflict:
            rules.append(InducedRule(
                rule_id=f"modulo-{modulus}",
                family="modulo",
                parameters=(modulus,),
                output_map=tuple(sorted(mapping.items())),
                training_example_count=len(rows),
            ))

    values = sorted(row.input_value for row in rows)
    by_value = {row.input_value: row.output_value for row in rows}
    for left, right in zip(values, values[1:]):
        # Store a cut as the greatest observed integer on its lower side.
        cut = left
        lower = {by_value[value] for value in values if value <= cut}
        upper = {by_value[value] for value in values if value > cut}
        if len(lower) == 1 and len(upper) == 1 and lower != upper:
            rules.append(InducedRule(
                rule_id=f"threshold-{cut}",
                family="threshold",
                parameters=(cut,),
                output_map=((0, next(iter(lower))), (1, next(iter(upper)))),
                training_example_count=len(rows),
            ))
    return tuple(sorted(rules, key=lambda item: item.rule_id))


def derive_discriminating_proposals(
    rules: Iterable[InducedRule],
    probes: Iterable[tuple[str, int]],
    *,
    question_id: str,
) -> tuple[TestProposal, ...]:
    """Derive tests only where every induced rule makes a known prediction."""
    rule_rows = tuple(rules)
    if len(rule_rows) < 2:
        return ()
    if not isinstance(question_id, str) or not question_id.strip():
        raise ValueError("question_id must be non-empty")
    proposals = []
    seen = set()
    for test_id, value in probes:
        if not isinstance(test_id, str) or not test_id.strip() or test_id in seen:
            raise ValueError("probe test IDs must be non-empty and unique")
        seen.add(test_id)
        predictions = []
        for rule in rule_rows:
            outcome = rule.predict(value)
            if outcome is None:
                break
            predictions.append((rule.rule_id, outcome))
        else:
            if len({outcome for _, outcome in predictions}) > 1:
                proposals.append(TestProposal(
                    test_id=test_id,
                    question_id=question_id,
                    predictions=tuple(predictions),
                ))
    return tuple(proposals)
