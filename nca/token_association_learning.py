"""A minimal, auditable supervised association learner.

This learner memorizes teacher-labelled token-to-category associations. It is
intentionally not a tokenizer, pronunciation model, or semantic language model.
Its purpose is to test the first written-symbol recognition skill without a
foundation model, while making UNKNOWN and conflicting evidence explicit.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class LabeledToken:
    evidence_id: str
    token: str
    label: str


@dataclass(frozen=True)
class TokenAssociation:
    token: str
    label: str
    support: int
    alternatives: tuple[tuple[str, int], ...]


class TokenAssociationLearner:
    """Learn exact token/category associations from labelled teacher examples."""

    def __init__(self, min_support: int = 2, min_purity: float = 1.0) -> None:
        if type(min_support) is not int or min_support < 1:
            raise ValueError("min_support must be a positive integer")
        if isinstance(min_purity, bool) or not isinstance(min_purity, (int, float)) or not 0 < min_purity <= 1:
            raise ValueError("min_purity must be in (0, 1]")
        self.min_support = min_support
        self.min_purity = float(min_purity)
        self._counts: dict[str, Counter[str]] = {}
        self._fitted = False

    def fit(self, examples: Iterable[LabeledToken]) -> tuple[TokenAssociation, ...]:
        rows = tuple(examples)
        if not rows:
            raise ValueError("training examples must not be empty")
        evidence_ids: set[str] = set()
        staged: dict[str, Counter[str]] = {}
        for row in rows:
            if not isinstance(row, LabeledToken):
                raise ValueError("all training rows must be LabeledToken")
            if any(not isinstance(value, str) or not value.strip()
                   for value in (row.evidence_id, row.token, row.label)):
                raise ValueError("evidence_id, token, and label must be non-empty")
            if row.evidence_id in evidence_ids:
                raise ValueError("training evidence IDs must be unique")
            evidence_ids.add(row.evidence_id)
            staged.setdefault(row.token, Counter())[row.label] += 1

        self._counts = staged
        self._fitted = True
        return self.associations

    @property
    def associations(self) -> tuple[TokenAssociation, ...]:
        if not self._fitted:
            raise ValueError("fit must be called before reading associations")
        result = []
        for token, counts in sorted(self._counts.items()):
            ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
            label, support = ordered[0]
            alternatives = tuple(ordered[1:])
            result.append(TokenAssociation(token, label, support, alternatives))
        return tuple(result)

    def predict(self, token: str) -> dict:
        if not self._fitted:
            raise ValueError("fit must be called before predict")
        if not isinstance(token, str) or not token:
            raise ValueError("token must be a non-empty string")
        counts = self._counts.get(token)
        if counts is None:
            return {"token": token, "status": "UNKNOWN", "label": None,
                    "support": 0, "purity": 0.0, "evidence": []}
        ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        label, support = ordered[0]
        total = sum(counts.values())
        purity = support / total
        if support < self.min_support or purity < self.min_purity:
            status, predicted = "CONFLICT", None
        else:
            status, predicted = "PREDICTED", label
        return {
            "token": token,
            "status": status,
            "label": predicted,
            "support": support,
            "purity": purity,
            "evidence": [{"label": name, "count": count} for name, count in ordered],
        }


def evaluate(
    learner: TokenAssociationLearner,
    heldout: Iterable[LabeledToken],
    abstention_labels: Iterable[str] = (),
) -> dict:
    """Evaluate held-out labels, optionally crediting explicit UNKNOWN abstentions.

    A label in abstention_labels means the example is outside the task's declared
    scope and the correct behavior is UNKNOWN, not a forced class prediction.
    This never updates the learner.
    """
    rows = tuple(heldout)
    if not rows:
        raise ValueError("heldout examples must not be empty")
    expected_abstentions = frozenset(abstention_labels)
    if any(not isinstance(label, str) or not label.strip()
           for label in expected_abstentions):
        raise ValueError("abstention labels must be non-empty strings")

    covered = correct_predictions = abstained = correct_abstentions = 0
    unknown = conflicts = 0
    results = []
    for row in rows:
        prediction = learner.predict(row.token)
        status = prediction["status"]
        is_covered = status == "PREDICTED"
        is_correct_prediction = is_covered and prediction["label"] == row.label
        is_correct_abstention = (
            status == "UNKNOWN" and row.label in expected_abstentions
        )
        covered += int(is_covered)
        correct_predictions += int(is_correct_prediction)
        abstained += int(not is_covered)
        correct_abstentions += int(is_correct_abstention)
        unknown += int(status == "UNKNOWN")
        conflicts += int(status == "CONFLICT")
        results.append({
            "evidence_id": row.evidence_id,
            "token": row.token,
            "expected": row.label,
            "predicted": prediction["label"],
            "status": status,
            "correct": is_correct_prediction or is_correct_abstention,
            "correct_abstention": is_correct_abstention,
        })

    correct = correct_predictions + correct_abstentions
    return {
        "total": len(rows),
        "covered": covered,
        "abstained": abstained,
        "unknown": unknown,
        "conflicts": conflicts,
        "correct_predictions": correct_predictions,
        "correct_abstentions": correct_abstentions,
        "incorrect_abstentions": abstained - correct_abstentions,
        "correct": correct,
        "coverage": covered / len(rows),
        "accuracy": correct / len(rows),
        "selective_accuracy": correct_predictions / covered if covered else None,
        "results": results,
    }
