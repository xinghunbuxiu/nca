"""Hypothesis-preserving SEGMENTATION-03 candidate/evidence integration.

Candidate occurrences remain overlapping hypotheses. Feedback is scoped to one
registered occurrence and never deletes the candidate or its discovery evidence.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Mapping, Sequence

from nca.segmentation03_feedback import OccurrenceFeedback, OccurrenceFeedbackLedger


@dataclass(frozen=True)
class CandidateOccurrence:
    candidate_id: str
    surface: str
    observation_id: str
    start: int
    end: int
    discovery_evidence_ids: tuple[str, ...] = ()


class CandidateHypothesisStore:
    """Append-only candidate inventory joined to occurrence-scoped feedback."""

    def __init__(self, observations: Mapping[str, str]):
        self._observations = dict(observations)
        self._feedback = OccurrenceFeedbackLedger(self._observations)
        self._occurrences: list[CandidateOccurrence] = []
        self._keys: set[tuple[str, int, int]] = set()
        self._candidate_surfaces: dict[str, str] = {}

    def add_occurrence(
        self,
        candidate_id: str,
        observation_id: str,
        start: int,
        end: int,
        discovery_evidence_ids: Sequence[str] = (),
    ) -> CandidateOccurrence:
        if not isinstance(candidate_id, str) or not candidate_id.strip():
            raise ValueError("candidate_id must be non-empty")
        if observation_id not in self._observations:
            raise ValueError("unknown observation_id")
        text = self._observations[observation_id]
        if (type(start) is not int or type(end) is not int or start < 0
                or end <= start or end > len(text)):
            raise ValueError("candidate span must be a valid in-range integer pair")
        surface = text[start:end]
        prior_surface = self._candidate_surfaces.get(candidate_id)
        if prior_surface is not None and prior_surface != surface:
            raise ValueError("one candidate_id cannot refer to different surfaces")
        key = (observation_id, start, end)
        if key in self._keys:
            raise ValueError("candidate occurrence already exists")
        if isinstance(discovery_evidence_ids, (str, bytes)):
            raise ValueError("discovery_evidence_ids must be a sequence of IDs")
        evidence = tuple(discovery_evidence_ids)
        if any(not isinstance(x, str) or not x.strip() for x in evidence):
            raise ValueError("discovery evidence IDs must be non-empty strings")
        if len(evidence) != len(set(evidence)):
            raise ValueError("discovery evidence IDs must be unique")
        occurrence = CandidateOccurrence(
            candidate_id, surface, observation_id, start, end, evidence
        )
        self._occurrences.append(occurrence)
        self._keys.add(key)
        self._candidate_surfaces[candidate_id] = surface
        return occurrence

    def append_feedback(self, event: OccurrenceFeedback) -> dict:
        key = (event.observation_id, event.start, event.end)
        if key not in self._keys:
            raise ValueError("feedback must target a registered candidate occurrence")
        return self._feedback.append(event)

    def occurrence_status(self, candidate_id: str, observation_id: str,
                          start: int, end: int) -> dict:
        occurrence = self._find(candidate_id, observation_id, start, end)
        result = self._feedback.occurrence_status(observation_id, start, end)
        result["candidate_id"] = occurrence.candidate_id
        result["discovery_evidence_ids"] = list(occurrence.discovery_evidence_ids)
        return result

    def candidate_status(self, candidate_id: str) -> dict:
        if candidate_id not in self._candidate_surfaces:
            raise ValueError("unknown candidate_id")
        rows = [x for x in self._occurrences if x.candidate_id == candidate_id]
        statuses = [
            self._feedback.occurrence_status(x.observation_id, x.start, x.end)["status"]
            for x in rows
        ]
        status_set = set(statuses)
        if "CONFLICT" in status_set:
            aggregate = "CONFLICTING_OCCURRENCE_EVIDENCE"
        elif "SUPPORTED_HERE" in status_set and "REJECTED_HERE" in status_set:
            aggregate = "CONTEXT_DEPENDENT"
        elif "SUPPORTED_HERE" in status_set:
            aggregate = "HAS_SUPPORTED_OCCURRENCE"
        elif "REJECTED_HERE" in status_set:
            aggregate = "HAS_REJECTED_OCCURRENCE"
        elif "UNKNOWN" in status_set:
            aggregate = "UNRESOLVED"
        else:
            aggregate = "UNREVIEWED"
        return {
            "candidate_id": candidate_id,
            "surface": self._candidate_surfaces[candidate_id],
            "status": aggregate,
            "occurrence_count": len(rows),
            "occurrence_status_counts": {
                name: statuses.count(name) for name in sorted(set(statuses))
            },
            "discovery_evidence_ids": sorted({
                evidence_id for row in rows
                for evidence_id in row.discovery_evidence_ids
            }),
        }

    def occurrences(self, candidate_id: str | None = None) -> tuple[CandidateOccurrence, ...]:
        if candidate_id is not None and candidate_id not in self._candidate_surfaces:
            raise ValueError("unknown candidate_id")
        return tuple(x for x in self._occurrences
                     if candidate_id is None or x.candidate_id == candidate_id)

    def candidate_ids(self) -> tuple[str, ...]:
        return tuple(self._candidate_surfaces)

    def observation_text(self, observation_id: str) -> str:
        if observation_id not in self._observations:
            raise ValueError("unknown observation_id")
        return self._observations[observation_id]

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "candidate_occurrences": [
                {**asdict(x), "discovery_evidence_ids": list(x.discovery_evidence_ids)}
                for x in self._occurrences
            ],
            "feedback": self._feedback.snapshot(),
        }

    @classmethod
    def restore(cls, observations: Mapping[str, str], snapshot: dict) -> "CandidateHypothesisStore":
        if (not isinstance(snapshot, dict)
                or set(snapshot) != {"schema_version", "candidate_occurrences", "feedback"}
                or snapshot["schema_version"] != 1
                or not isinstance(snapshot["candidate_occurrences"], list)):
            raise ValueError("invalid candidate store snapshot schema")
        store = cls(observations)
        for raw in snapshot["candidate_occurrences"]:
            if not isinstance(raw, dict) or set(raw) != {
                "candidate_id", "surface", "observation_id", "start", "end",
                "discovery_evidence_ids",
            }:
                raise ValueError("invalid candidate occurrence snapshot")
            row = store.add_occurrence(
                raw["candidate_id"], raw["observation_id"], raw["start"],
                raw["end"], raw["discovery_evidence_ids"],
            )
            if row.surface != raw["surface"]:
                raise ValueError("candidate surface does not match source observation")
        store._feedback = OccurrenceFeedbackLedger.restore(
            observations, snapshot["feedback"]
        )
        for event in store._feedback.events():
            if (event.observation_id, event.start, event.end) not in store._keys:
                raise ValueError("feedback references an unregistered candidate occurrence")
        return store

    def _find(self, candidate_id: str, observation_id: str,
              start: int, end: int) -> CandidateOccurrence:
        for row in self._occurrences:
            if (row.candidate_id, row.observation_id, row.start, row.end) == (
                candidate_id, observation_id, start, end
            ):
                return row
        raise ValueError("unknown candidate occurrence")
