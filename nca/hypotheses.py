"""Append-only competing hypotheses and linked evidence.

This is a bookkeeping primitive, not an inference engine. It preserves multiple
candidate explanations and evidence polarity without scoring or promotion.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable


EVIDENCE_RELATIONS = frozenset({"SUPPORTS", "CHALLENGES", "LIMITS"})


@dataclass(frozen=True)
class Hypothesis:
    hypothesis_id: str
    question_id: str
    claim: str
    prediction: str
    scope: str
    status: str = "CANDIDATE"

    def validate(self) -> None:
        for name in ("hypothesis_id", "question_id", "claim", "prediction", "scope"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.status != "CANDIDATE":
            raise ValueError("hypotheses must remain CANDIDATE until a separate assessment protocol exists")


@dataclass(frozen=True)
class HypothesisEvidence:
    evidence_id: str
    hypothesis_id: str
    observation_id: str
    relation: str
    note: str

    def validate(self) -> None:
        for name in ("evidence_id", "hypothesis_id", "observation_id", "note"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.relation not in EVIDENCE_RELATIONS:
            raise ValueError("relation must be SUPPORTS, CHALLENGES, or LIMITS")


class HypothesisRecord:
    """Append-only hypotheses and evidence linked to known observations."""

    def __init__(
        self,
        observation_ids: Iterable[str] = (),
        hypotheses: Iterable[Hypothesis] = (),
        evidence: Iterable[HypothesisEvidence] = (),
    ) -> None:
        self._observation_ids: set[str] = set()
        self._hypotheses: dict[str, Hypothesis] = {}
        self._evidence: dict[str, HypothesisEvidence] = {}
        for observation_id in observation_ids:
            if not isinstance(observation_id, str) or not observation_id.strip():
                raise ValueError("observation_id must be a non-empty string")
            self._observation_ids.add(observation_id)
        for hypothesis in hypotheses:
            self.add_hypothesis(hypothesis)
        for item in evidence:
            self.add_evidence(item)

    @property
    def hypotheses(self) -> tuple[Hypothesis, ...]:
        return tuple(self._hypotheses.values())

    @property
    def evidence(self) -> tuple[HypothesisEvidence, ...]:
        return tuple(self._evidence.values())

    @property
    def observation_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._observation_ids))

    def add_observation_reference(self, observation_id: str) -> bool:
        if not isinstance(observation_id, str) or not observation_id.strip():
            raise ValueError("observation_id must be a non-empty string")
        if observation_id in self._observation_ids:
            return False
        self._observation_ids.add(observation_id)
        return True

    def add_hypothesis(self, hypothesis: Hypothesis) -> bool:
        hypothesis.validate()
        existing = self._hypotheses.get(hypothesis.hypothesis_id)
        if existing is not None:
            if existing != hypothesis:
                raise ValueError("hypothesis_id already exists with different content")
            return False
        self._hypotheses[hypothesis.hypothesis_id] = hypothesis
        return True

    def add_evidence(self, item: HypothesisEvidence) -> bool:
        item.validate()
        if item.hypothesis_id not in self._hypotheses:
            raise ValueError("evidence requires an existing hypothesis")
        if item.observation_id not in self._observation_ids:
            raise ValueError("evidence requires an existing observation reference")
        existing = self._evidence.get(item.evidence_id)
        if existing is not None:
            if existing != item:
                raise ValueError("evidence_id already exists with different content")
            return False
        self._evidence[item.evidence_id] = item
        return True

    def hypotheses_for(self, question_id: str) -> tuple[Hypothesis, ...]:
        return tuple(item for item in self.hypotheses if item.question_id == question_id)

    def evidence_for(self, hypothesis_id: str) -> tuple[HypothesisEvidence, ...]:
        if hypothesis_id not in self._hypotheses:
            raise ValueError("unknown hypothesis_id")
        return tuple(item for item in self.evidence if item.hypothesis_id == hypothesis_id)

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "observation_ids": list(self.observation_ids),
            "hypotheses": [asdict(item) for item in self.hypotheses],
            "evidence": [asdict(item) for item in self.evidence],
        }

    @classmethod
    def restore(cls, payload: dict) -> "HypothesisRecord":
        if not isinstance(payload, dict) or type(payload.get("schema_version")) is not int or payload["schema_version"] != 1:
            raise ValueError("unsupported hypothesis record schema")
        if set(payload) != {"schema_version", "observation_ids", "hypotheses", "evidence"}:
            raise ValueError("invalid hypothesis snapshot fields")
        if not all(isinstance(payload[name], list) for name in ("observation_ids", "hypotheses", "evidence")):
            raise ValueError("hypothesis snapshot requires lists")
        hypotheses = []
        for row in payload["hypotheses"]:
            if not isinstance(row, dict) or set(row) != {
                "hypothesis_id", "question_id", "claim", "prediction", "scope", "status"
            }:
                raise ValueError("invalid hypothesis record")
            hypotheses.append(Hypothesis(**row))
        evidence = []
        for row in payload["evidence"]:
            if not isinstance(row, dict) or set(row) != {
                "evidence_id", "hypothesis_id", "observation_id", "relation", "note"
            }:
                raise ValueError("invalid hypothesis evidence record")
            evidence.append(HypothesisEvidence(**row))
        return cls(payload["observation_ids"], hypotheses, evidence)
