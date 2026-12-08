"""Append-only experience and auditable incremental rule revision.

This module rebuilds the bounded NCA-0.9 rule set after each observation.
It is intentionally simple and deterministic; it is not online neural learning.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Iterable

from .learning import Example, LearnedRule, RuleLearner

SCHEMA_VERSION = 1


class IncrementalRuleLearner:
    def __init__(self, min_support: int = 2, min_precision: float = 0.8) -> None:
        self._learner = RuleLearner(min_support=min_support, min_precision=min_precision)
        self.examples: list[Example] = []
        self.events: list[dict] = []

    @property
    def rules(self) -> tuple[LearnedRule, ...]:
        return self._learner.rules

    @property
    def min_support(self) -> int:
        return self._learner.min_support

    @property
    def min_precision(self) -> float:
        return self._learner.min_precision

    def observe(self, example: Example) -> tuple[dict, ...]:
        """Append one unique entity observation, revise rules, and return new events."""
        if not isinstance(example, Example):
            raise TypeError("example must be an Example")
        if any(row.entity == example.entity for row in self.examples):
            raise ValueError(f"entity already observed: {example.entity}")
        # Validate the row before mutating persistent in-memory state.
        candidate_rows = [*self.examples, example]
        candidate_learner = RuleLearner(self.min_support, self.min_precision)
        candidate_learner.fit(candidate_rows)

        before = {(r.feature, r.label): r for r in self.rules}
        after = {(r.feature, r.label): r for r in candidate_learner.rules}
        candidate_metrics = self._candidate_metrics(candidate_rows)
        new_events = []

        for key in sorted(after.keys() - before.keys()):
            rule = after[key]
            new_events.append({
                "type": "RULE_CONFIRMED",
                "feature": rule.feature,
                "label": rule.label,
                "support": rule.support,
                "counterexamples": rule.counterexamples,
                "precision": rule.precision,
                "evidence_entities": list(rule.evidence_entities),
            })

        for key in sorted(before.keys() - after.keys()):
            old = before[key]
            metrics = candidate_metrics.get(key)
            new_events.append({
                "type": "RULE_REVOKED",
                "feature": old.feature,
                "label": old.label,
                "previous_support": old.support,
                "previous_counterexamples": old.counterexamples,
                "previous_precision": old.precision,
                "support": metrics["support"] if metrics else 0,
                "counterexamples": metrics["counterexamples"] if metrics else 0,
                "precision": metrics["precision"] if metrics else 0.0,
            })

        for key in sorted(before.keys() & after.keys()):
            old, current = before[key], after[key]
            if (old.support, old.counterexamples, old.precision) != (
                current.support, current.counterexamples, current.precision
            ):
                new_events.append({
                    "type": "RULE_WEAKENED" if current.precision < old.precision else "RULE_STRENGTHENED",
                    "feature": current.feature,
                    "label": current.label,
                    "previous_support": old.support,
                    "previous_counterexamples": old.counterexamples,
                    "previous_precision": old.precision,
                    "support": current.support,
                    "counterexamples": current.counterexamples,
                    "precision": current.precision,
                })

        self.examples.append(example)
        self._learner = candidate_learner
        self.events.extend(new_events)
        return tuple(dict(event) for event in new_events)

    @staticmethod
    def _candidate_metrics(rows: Iterable[Example]) -> dict[tuple[str, str], dict]:
        data = tuple(rows)
        features = {feature for row in data for feature in row.features}
        labels = {row.label for row in data}
        result = {}
        for feature in features:
            matching = [row for row in data if feature in row.features]
            for label in labels:
                support = sum(row.label == label for row in matching)
                if support:
                    result[(feature, label)] = {
                        "support": support,
                        "counterexamples": len(matching) - support,
                        "precision": support / len(matching),
                    }
        return result

    def predict(self, entity: str, features: Iterable[str]) -> dict:
        return self._learner.predict(entity, features)

    def snapshot(self) -> dict:
        return {
            "schema_version": SCHEMA_VERSION,
            "min_support": self.min_support,
            "min_precision": self.min_precision,
            "examples": [
                {"entity": row.entity, "features": list(row.features), "label": row.label}
                for row in self.examples
            ],
            "events": [dict(event) for event in self.events],
        }

    @classmethod
    def restore(cls, data: dict) -> "IncrementalRuleLearner":
        if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("unsupported or missing snapshot schema_version")
        learner = cls(data.get("min_support"), data.get("min_precision"))
        rows = []
        for item in data.get("examples", []):
            if not isinstance(item, dict):
                raise ValueError("invalid example record")
            rows.append(Example(
                entity=item.get("entity"),
                features=tuple(item.get("features", ())),
                label=item.get("label"),
            ))
        if rows:
            learner._learner.fit(rows)
        learner.examples = rows
        events = data.get("events", [])
        if not isinstance(events, list) or any(
            not isinstance(event, dict) or not isinstance(event.get("type"), str)
            for event in events
        ):
            raise ValueError("invalid event log")
        learner.events = [dict(event) for event in events]
        return learner
