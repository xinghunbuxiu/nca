"""Structured, provenance-preserving references to prior observations.

The resolver locates records; it does not infer that a located observation is true
or that every fact extracted from it is the intended target.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable


@dataclass(frozen=True)
class ObservationReference:
    kind: str
    ordinal: int | None = None
    anchor_observation_id: str | None = None

    def validate(self) -> None:
        if self.kind == "ORDINAL":
            if type(self.ordinal) is not int or self.ordinal < 1 or self.anchor_observation_id is not None:
                raise ValueError("ORDINAL references require a positive ordinal only")
            return
        if self.kind == "ANCHORED":
            if not isinstance(self.anchor_observation_id, str) or not self.anchor_observation_id.strip():
                raise ValueError("ANCHORED references require an observation id")
            if self.ordinal is not None:
                raise ValueError("ANCHORED references cannot include an ordinal")
            return
        raise ValueError("unsupported observation reference kind")


@dataclass(frozen=True)
class ObservationCandidate:
    sequence: int
    observation_id: str
    source_id: str
    content: str
    fact_count: int
    event_sequences: tuple[int, ...]


@dataclass(frozen=True)
class ObservationResolution:
    status: str
    reference: ObservationReference
    candidates: tuple[ObservationCandidate, ...]

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "reference": asdict(self.reference),
            "candidates": [asdict(candidate) for candidate in self.candidates],
        }


class ObservationReferenceResolver:
    """Resolve explicit ordinal or exact-anchor references without recency guessing."""

    def __init__(self, observations: Iterable, facts: Iterable = (), events: Iterable[dict] = ()) -> None:
        self.observations = tuple(observations)
        self.facts = tuple(facts)
        self.events = tuple(dict(event) for event in events)

    def _candidate(self, index: int) -> ObservationCandidate:
        observation = self.observations[index]
        observation_id = observation.observation_id
        fact_count = sum(1 for fact in self.facts if fact.source == observation_id)
        event_sequences = tuple(
            event["sequence"] for event in self.events
            if event.get("source") == observation_id or event.get("source_id") == observation_id
        )
        return ObservationCandidate(
            sequence=index + 1,
            observation_id=observation_id,
            source_id=observation.source_id,
            content=observation.content,
            fact_count=fact_count,
            event_sequences=event_sequences,
        )

    def resolve(self, reference: ObservationReference) -> ObservationResolution:
        reference.validate()
        if reference.kind == "ORDINAL":
            index = reference.ordinal - 1
            if index >= len(self.observations):
                return ObservationResolution("NOT_FOUND", reference, ())
            return ObservationResolution("UNIQUE", reference, (self._candidate(index),))

        matches = [
            index for index, observation in enumerate(self.observations)
            if observation.observation_id == reference.anchor_observation_id
        ]
        if not matches:
            return ObservationResolution("NOT_FOUND", reference, ())
        candidates = tuple(self._candidate(index) for index in matches)
        return ObservationResolution("UNIQUE" if len(candidates) == 1 else "AMBIGUOUS", reference, candidates)


@dataclass(frozen=True)
class FactReference:
    """Explicit archive-position reference; ordinal is one-based and immutable."""
    kind: str
    ordinal: int | None = None

    def validate(self) -> None:
        if self.kind != "ORDINAL" or type(self.ordinal) is not int or self.ordinal < 1:
            raise ValueError("fact references require a positive one-based ORDINAL")


@dataclass(frozen=True)
class FactCandidate:
    sequence: int
    subject: str
    relation: str
    object: str
    polarity: bool
    source_id: str
    evidence: str
    status: str
    revision_ids: tuple[str, ...]


@dataclass(frozen=True)
class FactResolution:
    status: str
    reference: FactReference
    candidates: tuple[FactCandidate, ...]

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "reference": asdict(self.reference),
            "candidates": [asdict(candidate) for candidate in self.candidates],
        }


class FactReferenceResolver:
    """Resolve fact ordinals against append-only archive order, never active-list order."""
    def __init__(self, facts: Iterable, revisions: Iterable = ()) -> None:
        self.facts = tuple(facts)
        self.revisions = tuple(revisions)

    def resolve(self, reference: FactReference) -> FactResolution:
        reference.validate()
        index = reference.ordinal - 1
        if index >= len(self.facts):
            return FactResolution("NOT_FOUND", reference, ())
        fact = self.facts[index]
        key = fact.key()
        superseded = {
            (r.subject, r.relation, r.previous_object, r.previous_polarity,
             r.previous_evidence, r.previous_source)
            for r in self.revisions
        }
        is_superseded = (
            fact.subject, fact.relation, fact.object, fact.polarity,
            fact.evidence, fact.source
        ) in superseded
        related = tuple(
            r.revision_id for r in self.revisions
            if (r.subject == fact.subject and r.relation == fact.relation
                and ((r.previous_source == fact.source and
                      r.previous_object == fact.object and
                      r.previous_polarity == fact.polarity and
                      (not r.previous_evidence or r.previous_evidence == fact.evidence))
                     or (r.replacement_source == fact.source and
                         r.replacement_object == fact.object and
                         r.replacement_polarity == fact.polarity and
                         (not r.replacement_evidence or r.replacement_evidence == fact.evidence))))
        )
        candidate = FactCandidate(
            sequence=index + 1, subject=fact.subject, relation=fact.relation,
            object=fact.object, polarity=fact.polarity, source_id=fact.source,
            evidence=fact.evidence, status="SUPERSEDED" if is_superseded else "ACTIVE",
            revision_ids=related,
        )
        return FactResolution("UNIQUE", reference, (candidate,))
