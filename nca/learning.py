"""Small, auditable feature-to-class rule induction from labeled examples.

This is a deliberately narrow supervised learner, not autonomous language learning.
It proposes one-feature rules and rejects rules with too many counterexamples.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Example:
    entity: str
    features: tuple[str, ...]
    label: str


@dataclass(frozen=True)
class LearnedRule:
    feature: str
    label: str
    support: int
    counterexamples: int
    precision: float
    evidence_entities: tuple[str, ...]


class RuleLearner:
    def __init__(self, min_support: int = 2, min_precision: float = 0.8) -> None:
        if min_support < 1:
            raise ValueError("min_support must be >= 1")
        if not 0.0 < min_precision <= 1.0:
            raise ValueError("min_precision must be in (0, 1]")
        self.min_support = min_support
        self.min_precision = min_precision
        self.rules: tuple[LearnedRule, ...] = ()

    def fit(self, examples: Iterable[Example]) -> tuple[LearnedRule, ...]:
        rows = tuple(examples)
        if not rows:
            raise ValueError("training examples must not be empty")
        if len({row.entity for row in rows}) != len(rows):
            raise ValueError("entity identifiers must be unique")
        if any(not row.entity.strip() or not row.label.strip()
               or not row.features or any(not f.strip() for f in row.features)
               for row in rows):
            raise ValueError("examples require entity, label, and non-empty features")

        labels = sorted({row.label for row in rows})
        features = sorted({feature for row in rows for feature in set(row.features)})
        proposed = []
        for feature in features:
            matching = [row for row in rows if feature in row.features]
            for label in labels:
                supporters = [row for row in matching if row.label == label]
                counterexamples = len(matching) - len(supporters)
                support = len(supporters)
                precision = support / len(matching) if matching else 0.0
                if support >= self.min_support and precision >= self.min_precision:
                    proposed.append(LearnedRule(
                        feature=feature,
                        label=label,
                        support=support,
                        counterexamples=counterexamples,
                        precision=precision,
                        evidence_entities=tuple(sorted(row.entity for row in supporters)),
                    ))
        self.rules = tuple(sorted(proposed, key=lambda r: (r.feature, r.label)))
        return self.rules

    def predict(self, entity: str, features: Iterable[str]) -> dict:
        feature_set = frozenset(features)
        if not entity.strip():
            raise ValueError("entity must be non-empty")
        matched = [rule for rule in self.rules if rule.feature in feature_set]
        labels = sorted({rule.label for rule in matched})
        if not labels:
            status, label = "UNKNOWN", None
        elif len(labels) > 1:
            status, label = "CONFLICT", None
        else:
            status, label = "PREDICTED", labels[0]
        return {
            "entity": entity,
            "status": status,
            "label": label,
            "rules": [
                {
                    "feature": rule.feature,
                    "label": rule.label,
                    "support": rule.support,
                    "counterexamples": rule.counterexamples,
                    "precision": rule.precision,
                    "evidence_entities": list(rule.evidence_entities),
                }
                for rule in matched
            ],
        }


def evaluate(learner: RuleLearner, examples: Iterable[Example]) -> dict:
    """Evaluate held-out examples without updating the learner."""
    rows = tuple(examples)
    if not rows:
        raise ValueError("evaluation examples must not be empty")
    correct = 0
    covered = 0
    results = []
    for row in rows:
        prediction = learner.predict(row.entity, row.features)
        is_covered = prediction["status"] == "PREDICTED"
        covered += int(is_covered)
        is_correct = is_covered and prediction["label"] == row.label
        correct += int(is_correct)
        results.append({
            "entity": row.entity,
            "expected": row.label,
            "predicted": prediction["label"],
            "status": prediction["status"],
            "correct": is_correct,
        })
    return {
        "total": len(rows),
        "covered": covered,
        "coverage": covered / len(rows),
        "correct": correct,
        "accuracy": correct / len(rows),
        "selective_accuracy": correct / covered if covered else None,
        "results": results,
    }
