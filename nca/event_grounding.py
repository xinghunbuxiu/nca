"""Ground language observations in independently identified events.

Raw expressions are archived before interpretation. Event links require an
independent evidence source; the learner never manufactures event identity from
string similarity. Conflicting links are retained and force abstention.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable


_ALLOWED_EVIDENCE = {
    "USER_CONFIRMED",
    "EXTERNAL_OBSERVATION",
    "TASK_OUTCOME",
}


@dataclass(frozen=True)
class LanguageObservation:
    observation_id: str
    raw_text: str
    source_id: str


@dataclass(frozen=True)
class EventGrounding:
    grounding_id: str
    observation_id: str
    event_id: str
    evidence_kind: str
    evidence_source_id: str
    evidence_note: str = ""


class EventGroundingArchive:
    """Append-only observation and event-grounding archive."""

    def __init__(
        self,
        observations: Iterable[LanguageObservation] = (),
        groundings: Iterable[EventGrounding] = (),
    ) -> None:
        self._observations: list[LanguageObservation] = []
        self._groundings: list[EventGrounding] = []
        for observation in observations:
            self.add_observation(observation)
        for grounding in groundings:
            self.add_grounding(grounding)

    @property
    def observations(self) -> tuple[LanguageObservation, ...]:
        return tuple(self._observations)

    @property
    def groundings(self) -> tuple[EventGrounding, ...]:
        return tuple(self._groundings)

    def add_observation(self, observation: LanguageObservation) -> bool:
        if not isinstance(observation, LanguageObservation):
            raise TypeError("observation must be a LanguageObservation")
        for value in (observation.observation_id, observation.raw_text, observation.source_id):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("observation ID, raw text and source ID are required")
        if any(x.observation_id == observation.observation_id for x in self._observations):
            existing = next(x for x in self._observations
                            if x.observation_id == observation.observation_id)
            if existing != observation:
                raise ValueError("observation ID cannot be reused with different content")
            return False
        self._observations.append(observation)
        return True

    def add_grounding(self, grounding: EventGrounding) -> bool:
        if not isinstance(grounding, EventGrounding):
            raise TypeError("grounding must be an EventGrounding")
        for value in (
            grounding.grounding_id, grounding.observation_id, grounding.event_id,
            grounding.evidence_kind, grounding.evidence_source_id,
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("grounding identifiers and evidence fields are required")
        if grounding.evidence_kind not in _ALLOWED_EVIDENCE:
            raise ValueError("event identity requires independent evidence, not model inference")
        if not any(x.observation_id == grounding.observation_id for x in self._observations):
            raise ValueError("grounding must reference an archived language observation")
        if any(x.grounding_id == grounding.grounding_id for x in self._groundings):
            existing = next(x for x in self._groundings
                            if x.grounding_id == grounding.grounding_id)
            if existing != grounding:
                raise ValueError("grounding ID cannot be reused with different evidence")
            return False
        self._groundings.append(grounding)
        return True

    def _event_ids(self, observation_id: str) -> set[str]:
        return {x.event_id for x in self._groundings
                if x.observation_id == observation_id}

    def compare(self, first_observation_id: str, second_observation_id: str) -> dict:
        if first_observation_id == second_observation_id:
            raise ValueError("comparison requires two different observation IDs")
        known = {x.observation_id for x in self._observations}
        if first_observation_id not in known or second_observation_id not in known:
            return {"status": "UNKNOWN_OBSERVATION", "relation": "UNRESOLVED"}
        first = self._event_ids(first_observation_id)
        second = self._event_ids(second_observation_id)
        if len(first) > 1 or len(second) > 1:
            return {
                "status": "CONFLICTING_GROUNDING",
                "relation": "UNRESOLVED",
                "first_event_candidates": sorted(first),
                "second_event_candidates": sorted(second),
            }
        if not first or not second:
            return {"status": "INSUFFICIENT_GROUNDING", "relation": "UNRESOLVED"}
        if first == second:
            relation = "SAME_GROUNDED_EVENT"
            status = "SUPPORTED"
        else:
            # Distinct event identifiers do not establish semantic opposition:
            # they may describe separate instances of the same event type.
            relation = "NOT_ESTABLISHED"
            status = "DIFFERENT_EVENT_IDENTITIES_ONLY"
        evidence = [
            asdict(x) for x in self._groundings
            if x.observation_id in {first_observation_id, second_observation_id}
        ]
        return {
            "status": status,
            "relation": relation,
            "first_event_candidates": sorted(first),
            "second_event_candidates": sorted(second),
            "evidence": evidence,
            "semantic_equivalence_claim": relation == "SAME_GROUNDED_EVENT",
            "semantic_contradiction_claim": False,
        }

    def expression_groups(self) -> dict:
        """Group distinct expressions by grounded event, preserving all evidence."""
        grouped: dict[str, list[dict]] = {}
        for grounding in self._groundings:
            observation = next(x for x in self._observations
                               if x.observation_id == grounding.observation_id)
            grouped.setdefault(grounding.event_id, []).append({
                "observation_id": observation.observation_id,
                "raw_text": observation.raw_text,
                "source_id": observation.source_id,
                "grounding_id": grounding.grounding_id,
                "evidence_kind": grounding.evidence_kind,
                "evidence_source_id": grounding.evidence_source_id,
            })
        return {
            "groups": [
                {
                    "event_id": event_id,
                    "expressions": sorted(rows, key=lambda x: x["observation_id"]),
                    "distinct_expression_count": len({x["raw_text"] for x in rows}),
                    "interpretation": "EXPRESSIONS_LINKED_TO_SAME_GROUNDED_EVENT",
                }
                for event_id, rows in sorted(grouped.items())
            ],
            "limitations": [
                "same event does not prove unrestricted paraphrase equivalence",
                "different event IDs do not prove contradictory meanings",
                "grounding quality depends on the independent evidence source",
                "event identity is not inferred from lexical similarity",
            ],
        }
