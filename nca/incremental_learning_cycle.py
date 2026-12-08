"""Append-only incremental material ingestion for the bounded numeric learner.

This module tests whether new labelled observations can revise existing
candidate predictions without replacing old observations or candidates.
It is a bounded numeric experiment, not natural-language understanding.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import json
from typing import Iterable

from nca.candidate_revision import CandidateRevisionEvent, CandidateRevisionLedger, CandidateSpec
from nca.cognition import Observation
from nca.induction import induce_candidate_rules
from nca.learning_cycle import LearningCycleConfig, parse_numeric_observations


@dataclass(frozen=True)
class MaterialAssessment:
    material_id: str
    candidate_id: str
    status: str
    predicted_outcome: str | None
    observed_outcome: str
    reason: str


class IncrementalLearningCycle:
    """Append materials; retain candidates and append scoped evidence events."""

    def __init__(self, *, initial_observations: Iterable[Observation],
                 config: LearningCycleConfig, execution_provider: str) -> None:
        config.validate()
        if not isinstance(execution_provider, str) or not execution_provider.strip():
            raise ValueError("execution_provider must be declared")
        self.config = config
        self.execution_provider = execution_provider
        self.initial_observations = tuple(initial_observations)
        self.materials: list[Observation] = []
        examples = parse_numeric_observations(self.initial_observations)
        self.rules = {r.rule_id: r for r in induce_candidate_rules(
            examples, max_modulus=config.max_modulus
        )}
        self.ledger = CandidateRevisionLedger(
            CandidateSpec(r.rule_id, config.model_version, config.scope)
            for r in self.rules.values()
        )
        self.assessments: list[MaterialAssessment] = []

    @property
    def all_observations(self) -> tuple[Observation, ...]:
        return self.initial_observations + tuple(self.materials)

    def add_material(self, observation: Observation) -> tuple[MaterialAssessment, ...]:
        observation.validate()
        for old in self.all_observations:
            if old.observation_id == observation.observation_id:
                if old == observation:
                    return tuple(a for a in self.assessments
                                 if a.material_id == observation.observation_id)
                raise ValueError("observation_id already exists with different content")
        example = parse_numeric_observations((observation,))[0]
        if any(parse_numeric_observations((old,))[0].input_value == example.input_value
               for old in self.all_observations):
            # Repeated inputs are valid evidence, including contradictory labels.
            pass

        # Preserve the exact incoming material before any candidate evaluation.
        self.materials.append(observation)
        new_assessments = []
        for rule in tuple(self.rules.values()):
            predicted = rule.predict(example.input_value)
            if predicted is None:
                assessment = MaterialAssessment(
                    observation.observation_id, rule.rule_id, "UNKNOWN", None,
                    example.output_value, "candidate has no mapping for this input bucket",
                )
            else:
                event = CandidateRevisionEvent(
                    event_id=f"material:{observation.observation_id}:{rule.rule_id}",
                    candidate_id=rule.rule_id,
                    test_id=f"material:{observation.observation_id}",
                    observation=observation,
                    predicted_outcome=predicted,
                    observed_outcome=example.output_value,
                )
                self.ledger.append(event)
                assessment = MaterialAssessment(
                    observation.observation_id, rule.rule_id,
                    "SUPPORTS" if predicted == example.output_value else "CHALLENGES",
                    predicted, example.output_value,
                    "label comparison within the declared finite rule grammar",
                )
            self.assessments.append(assessment)
            new_assessments.append(assessment)

        # Discover only genuinely new rule identities; never replace old ones.
        examples = parse_numeric_observations(self.all_observations)
        try:
            discovered = induce_candidate_rules(
                examples, max_modulus=self.config.max_modulus
            )
        except ValueError:
            discovered = ()
        for rule in discovered:
            existing = self.rules.get(rule.rule_id)
            if existing is not None and existing.output_map == rule.output_map:
                continue
            if existing is not None:
                identity = json.dumps(
                    {"family": rule.family, "parameters": rule.parameters,
                     "output_map": rule.output_map},
                    ensure_ascii=False, sort_keys=True,
                )
                suffix = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:12]
                rule = replace(rule, rule_id=f"{rule.rule_id}@{suffix}")
            if rule.rule_id in self.rules:
                continue
            self.rules[rule.rule_id] = rule
            self.ledger.add_candidate(CandidateSpec(
                rule.rule_id, self.config.model_version, self.config.scope
            ))
        return tuple(new_assessments)

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "config": asdict(self.config),
            "execution_provider": self.execution_provider,
            "initial_observations": [asdict(x) for x in self.initial_observations],
            "materials": [asdict(x) for x in self.materials],
            "rules": [{
                "rule_id": r.rule_id, "family": r.family,
                "parameters": list(r.parameters),
                "output_map": [[k, v] for k, v in r.output_map],
                "training_example_count": r.training_example_count,
            } for r in self.rules.values()],
            "ledger": self.ledger.snapshot(),
            "assessments": [asdict(x) for x in self.assessments],
        }

    @classmethod
    def restore(cls, payload: dict) -> "IncrementalLearningCycle":
        expected = {"schema_version", "config", "execution_provider",
                    "initial_observations", "materials", "rules", "ledger",
                    "assessments"}
        if not isinstance(payload, dict) or set(payload) != expected:
            raise ValueError("invalid incremental checkpoint fields")
        if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
            raise ValueError("unsupported incremental checkpoint schema")
        def observations(rows):
            if not isinstance(rows, list):
                raise ValueError("checkpoint observations must be lists")
            result = []
            for row in rows:
                if not isinstance(row, dict) or set(row) != {
                    "observation_id", "content", "source_id", "modality", "content_sha256"
                }:
                    raise ValueError("invalid checkpoint observation")
                item = Observation(**row)
                item.validate()
                result.append(item)
            return tuple(result)
        session = cls(
            initial_observations=observations(payload["initial_observations"]),
            config=LearningCycleConfig(**payload["config"]),
            execution_provider=payload["execution_provider"],
        )
        for material in observations(payload["materials"]):
            session.add_material(material)
        if session.snapshot() != payload:
            raise ValueError("incremental checkpoint does not match deterministic replay")
        return session
