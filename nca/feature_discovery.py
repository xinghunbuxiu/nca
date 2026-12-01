"""Bounded, auditable feature discovery for NCA-1.2.

The learner searches combinations of already supplied features. It does not
extract features from raw text, invent labels, or infer causal relationships.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Iterable

from .learning import Example


@dataclass(frozen=True)
class FeatureCandidate:
    features: tuple[str, ...]
    label: str
    support: int
    counterexamples: int
    precision: float
    coverage: float
    score: float
    evidence_entities: tuple[str, ...]


class FeatureDiscovery:
    """Find compact, sufficiently supported feature conjunctions.

    Candidates are scored by precision * global training coverage, minus a
    configurable penalty for each feature beyond the first. A qualifying
    simpler rule subsumes a qualifying superset for the same label.
    """

    def __init__(
        self,
        min_support: int = 2,
        min_precision: float = 0.8,
        max_features: int = 2,
        max_candidates: int = 10_000,
        complexity_penalty: float = 0.02,
    ) -> None:
        if min_support < 1:
            raise ValueError("min_support must be >= 1")
        if not 0.0 < min_precision <= 1.0:
            raise ValueError("min_precision must be in (0, 1]")
        if max_features < 1:
            raise ValueError("max_features must be >= 1")
        if max_candidates < 1:
            raise ValueError("max_candidates must be >= 1")
        if complexity_penalty < 0.0:
            raise ValueError("complexity_penalty must be >= 0")
        self.min_support = min_support
        self.min_precision = min_precision
        self.max_features = max_features
        self.max_candidates = max_candidates
        self.complexity_penalty = complexity_penalty
        self.rules: tuple[FeatureCandidate, ...] = ()
        self.search_size = 0
        self.training_size = 0

    @staticmethod
    def _validate(rows: tuple[Example, ...]) -> None:
        if not rows:
            raise ValueError("training examples must not be empty")
        if any(not isinstance(row, Example) for row in rows):
            raise ValueError("all rows must be Example instances")
        if len({row.entity for row in rows}) != len(rows):
            raise ValueError("entity identifiers must be unique")
        for row in rows:
            if (
                not isinstance(row.entity, str)
                or not row.entity.strip()
                or not isinstance(row.label, str)
                or not row.label.strip()
                or not row.features
                or any(not isinstance(f, str) or not f.strip() for f in row.features)
            ):
                raise ValueError("examples require entity, label, and non-empty features")

    def fit(self, examples: Iterable[Example]) -> tuple[FeatureCandidate, ...]:
        rows = tuple(examples)
        self._validate(rows)
        vocabulary = sorted({feature for row in rows for feature in row.features})
        candidates = [
            combo
            for size in range(1, min(self.max_features, len(vocabulary)) + 1)
            for combo in combinations(vocabulary, size)
        ]
        if len(candidates) > self.max_candidates:
            raise ValueError(
                f"candidate search requires {len(candidates)} combinations; "
                f"max_candidates is {self.max_candidates}"
            )

        self.search_size = len(candidates)
        self.training_size = len(rows)
        labels = sorted({row.label for row in rows})
        proposed: list[FeatureCandidate] = []

        for feature_combo in candidates:
            matching = [
                row for row in rows
                if set(feature_combo).issubset(row.features)
            ]
            if not matching:
                continue
            for label in labels:
                supporters = [row for row in matching if row.label == label]
                support = len(supporters)
                precision = support / len(matching)
                if support < self.min_support or precision < self.min_precision:
                    continue
                coverage = support / len(rows)
                score = (
                    precision * coverage
                    - self.complexity_penalty * (len(feature_combo) - 1)
                )
                proposed.append(FeatureCandidate(
                    features=feature_combo,
                    label=label,
                    support=support,
                    counterexamples=len(matching) - support,
                    precision=precision,
                    coverage=coverage,
                    score=score,
                    evidence_entities=tuple(sorted(row.entity for row in supporters)),
                ))

        # A simpler qualifying rule for the same label makes its supersets
        # redundant. This is deliberately conservative: a pair survives when
        # neither of its single-feature subsets qualifies.
        accepted: list[FeatureCandidate] = []
        for candidate in sorted(
            proposed,
            key=lambda item: (
                len(item.features), -item.score, -item.precision,
                -item.support, item.features, item.label
            ),
        ):
            feature_set = set(candidate.features)
            subsumed = any(
                prior.label == candidate.label
                and set(prior.features).issubset(feature_set)
                for prior in accepted
            )
            if not subsumed:
                accepted.append(candidate)

        self.rules = tuple(sorted(
            accepted,
            key=lambda item: (
                -item.score, -item.precision, -item.support,
                len(item.features), item.features, item.label
            ),
        ))
        return self.rules

    def predict(self, entity: str, features: Iterable[str]) -> dict:
        if not isinstance(entity, str) or not entity.strip():
            raise ValueError("entity must be non-empty")
        feature_set = frozenset(features)
        matched = [
            rule for rule in self.rules
            if set(rule.features).issubset(feature_set)
        ]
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
                    "coverage": rule.coverage,
                    "score": rule.score,
                    "evidence_entities": list(rule.evidence_entities),
                }
                for rule in matched
            ],
        }


def evaluate(discoverer: FeatureDiscovery, examples: Iterable[Example]) -> dict:
    """Evaluate without updating discovery state."""
    rows = tuple(examples)
    if not rows:
        raise ValueError("evaluation examples must not be empty")
    correct = 0
    covered = 0
    results = []
    for row in rows:
        prediction = discoverer.predict(row.entity, row.features)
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
        "rule_count": len(discoverer.rules),
        "search_size": discoverer.search_size,
        "max_rule_features": max(
            (len(rule.features) for rule in discoverer.rules), default=0
        ),
        "results": results,
    }
