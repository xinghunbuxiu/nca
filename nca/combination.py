"""Bounded conjunction-rule induction for NCA-1.1.

Features and labels are supplied by the experiment dataset. This module learns
small conjunctions; it does not parse raw language or infer causality.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Iterable

from .learning import Example


@dataclass(frozen=True)
class CombinationRule:
    features: tuple[str, ...]
    label: str
    support: int
    counterexamples: int
    precision: float
    evidence_entities: tuple[str, ...]


class CombinationRuleLearner:
    def __init__(
        self,
        min_support: int = 2,
        min_precision: float = 0.8,
        max_features: int = 2,
    ) -> None:
        if min_support < 1:
            raise ValueError("min_support must be >= 1")
        if not 0.0 < min_precision <= 1.0:
            raise ValueError("min_precision must be in (0, 1]")
        if max_features < 1:
            raise ValueError("max_features must be >= 1")
        self.min_support = min_support
        self.min_precision = min_precision
        self.max_features = max_features
        self.rules: tuple[CombinationRule, ...] = ()

    def fit(self, examples: Iterable[Example]) -> tuple[CombinationRule, ...]:
        rows = tuple(examples)
        if not rows:
            raise ValueError("training examples must not be empty")
        if len({row.entity for row in rows}) != len(rows):
            raise ValueError("entity identifiers must be unique")
        if any(
            not isinstance(row, Example)
            or not isinstance(row.entity, str)
            or not row.entity.strip()
            or not isinstance(row.label, str)
            or not row.label.strip()
            or not row.features
            or any(not isinstance(feature, str) or not feature.strip()
                   for feature in row.features)
            for row in rows
        ):
            raise ValueError("examples require entity, label, and non-empty features")

        vocabulary = sorted({feature for row in rows for feature in row.features})
        candidates = [
            combo
            for size in range(1, min(self.max_features, len(vocabulary)) + 1)
            for combo in combinations(vocabulary, size)
        ]
        labels = sorted({row.label for row in rows})
        proposed = []
        for feature_set in candidates:
            matching = [row for row in rows if set(feature_set).issubset(row.features)]
            if not matching:
                continue
            for label in labels:
                supporters = [row for row in matching if row.label == label]
                support = len(supporters)
                counterexamples = len(matching) - support
                precision = support / len(matching)
                if support >= self.min_support and precision >= self.min_precision:
                    proposed.append(CombinationRule(
                        features=feature_set,
                        label=label,
                        support=support,
                        counterexamples=counterexamples,
                        precision=precision,
                        evidence_entities=tuple(sorted(row.entity for row in supporters)),
                    ))
        self.rules = tuple(sorted(
            proposed, key=lambda rule: (len(rule.features), rule.features, rule.label)
        ))
        return self.rules

    def predict(self, entity: str, features: Iterable[str]) -> dict:
        if not isinstance(entity, str) or not entity.strip():
            raise ValueError("entity must be non-empty")
        feature_set = frozenset(features)
        matched = [rule for rule in self.rules if set(rule.features).issubset(feature_set)]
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
                    "features": list(rule.features),
                    "label": rule.label,
                    "support": rule.support,
                    "counterexamples": rule.counterexamples,
                    "precision": rule.precision,
                    "evidence_entities": list(rule.evidence_entities),
                }
                for rule in matched
            ],
        }
