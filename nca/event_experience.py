"""Evidence-first abstraction over independently observed event instances.

The learner does not infer event classes from wording. An event class must be
independently adjudicated; feature observations retain their own provenance.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from typing import Iterable


_ALLOWED_EVIDENCE = {"USER_CONFIRMED", "EXTERNAL_OBSERVATION", "TASK_OUTCOME"}


@dataclass(frozen=True)
class EventInstance:
    event_id: str
    source_id: str


@dataclass(frozen=True)
class EventFeatureEvidence:
    evidence_id: str
    event_id: str
    feature_key: str
    feature_value: str
    evidence_kind: str
    evidence_source_id: str
    note: str = ""


@dataclass(frozen=True)
class EventConceptAdjudication:
    adjudication_id: str
    event_id: str
    concept_id: str
    evidence_kind: str
    evidence_source_id: str
    note: str = ""


class EventExperienceArchive:
    """Append-only event instances, feature observations and concept labels."""

    def __init__(
        self,
        events: Iterable[EventInstance] = (),
        features: Iterable[EventFeatureEvidence] = (),
        adjudications: Iterable[EventConceptAdjudication] = (),
    ) -> None:
        self._events: list[EventInstance] = []
        self._features: list[EventFeatureEvidence] = []
        self._adjudications: list[EventConceptAdjudication] = []
        for item in events:
            self.add_event(item)
        for item in features:
            self.add_feature(item)
        for item in adjudications:
            self.adjudicate(item)

    @property
    def events(self) -> tuple[EventInstance, ...]:
        return tuple(self._events)

    @property
    def features(self) -> tuple[EventFeatureEvidence, ...]:
        return tuple(self._features)

    @property
    def adjudications(self) -> tuple[EventConceptAdjudication, ...]:
        return tuple(self._adjudications)

    @staticmethod
    def _required(*values: str) -> None:
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise ValueError("all identifiers, feature values and evidence fields are required")

    @staticmethod
    def _independent(kind: str) -> None:
        if kind not in _ALLOWED_EVIDENCE:
            raise ValueError("event experience requires independent evidence, not model inference")

    @staticmethod
    def _append_unique(items: list, item, key: str, message: str) -> bool:
        existing = next((x for x in items if getattr(x, key) == getattr(item, key)), None)
        if existing is not None:
            if existing != item:
                raise ValueError(message)
            return False
        items.append(item)
        return True

    def add_event(self, event: EventInstance) -> bool:
        if not isinstance(event, EventInstance):
            raise TypeError("event must be an EventInstance")
        self._required(event.event_id, event.source_id)
        return self._append_unique(
            self._events, event, "event_id", "event ID cannot be reused with different content"
        )

    def add_feature(self, evidence: EventFeatureEvidence) -> bool:
        if not isinstance(evidence, EventFeatureEvidence):
            raise TypeError("evidence must be EventFeatureEvidence")
        self._required(
            evidence.evidence_id, evidence.event_id, evidence.feature_key,
            evidence.feature_value, evidence.evidence_kind, evidence.evidence_source_id,
        )
        self._independent(evidence.evidence_kind)
        if evidence.event_id not in {x.event_id for x in self._events}:
            raise ValueError("feature evidence must reference an archived event")
        return self._append_unique(
            self._features, evidence, "evidence_id",
            "feature evidence ID cannot be reused with different content",
        )

    def adjudicate(self, item: EventConceptAdjudication) -> bool:
        if not isinstance(item, EventConceptAdjudication):
            raise TypeError("item must be an EventConceptAdjudication")
        self._required(
            item.adjudication_id, item.event_id, item.concept_id,
            item.evidence_kind, item.evidence_source_id,
        )
        self._independent(item.evidence_kind)
        if item.event_id not in {x.event_id for x in self._events}:
            raise ValueError("concept adjudication must reference an archived event")
        return self._append_unique(
            self._adjudications, item, "adjudication_id",
            "adjudication ID cannot be reused with different content",
        )

    def event_concept_candidates(self, event_id: str) -> tuple[str, ...]:
        return tuple(sorted({
            x.concept_id for x in self._adjudications if x.event_id == event_id
        }))


class EventConceptLearner:
    """Derive invariant/variable feature hypotheses within adjudicated classes."""

    def __init__(self, archive: EventExperienceArchive) -> None:
        self.archive = archive

    def fit(self) -> dict:
        by_concept: dict[str, list[str]] = defaultdict(list)
        for event in self.archive.events:
            labels = self.archive.event_concept_candidates(event.event_id)
            if len(labels) == 1:
                by_concept[labels[0]].append(event.event_id)

        concepts = []
        for concept_id, event_ids in sorted(by_concept.items()):
            feature_values: dict[str, dict[str, set[str]]] = defaultdict(
                lambda: defaultdict(set)
            )
            feature_evidence: dict[str, list[dict]] = defaultdict(list)
            for row in self.archive.features:
                if row.event_id in event_ids:
                    feature_values[row.feature_key][row.event_id].add(row.feature_value)
                    feature_evidence[row.feature_key].append(asdict(row))

            summaries = []
            for key in sorted(feature_values):
                per_event = feature_values[key]
                conflicts = {
                    event_id: sorted(values) for event_id, values in per_event.items()
                    if len(values) > 1
                }
                missing = sorted(set(event_ids) - set(per_event))
                observed_values = sorted({
                    value for values in per_event.values() for value in values
                })
                if conflicts:
                    status = "CONFLICTING_EVIDENCE"
                elif missing:
                    status = "INCOMPLETE_COVERAGE"
                elif len(observed_values) == 1:
                    status = "INVARIANT_CANDIDATE"
                else:
                    status = "VARIABLE_CANDIDATE"
                summaries.append({
                    "feature_key": key,
                    "status": status,
                    "event_count": len(event_ids),
                    "observed_event_count": len(per_event),
                    "observed_values": observed_values,
                    "missing_event_ids": missing,
                    "conflicts_by_event": conflicts,
                    "evidence": sorted(
                        feature_evidence[key], key=lambda x: x["evidence_id"]
                    ),
                })
            concepts.append({
                "concept_id": concept_id,
                "adjudicated_event_count": len(event_ids),
                "event_ids": sorted(event_ids),
                "features": summaries,
                "class_identity_source": "INDEPENDENT_ADJUDICATION",
            })
        return {
            "status": "EVIDENCE_BOUNDED_EVENT_ABSTRACTIONS",
            "concept_count": len(concepts),
            "concepts": concepts,
            "limitations": [
                "concept membership is independently adjudicated, not inferred from language",
                "feature invariance is provisional and bounded by observed evidence",
                "missing and conflicting evidence is retained rather than imputed",
                "feature keys are source-defined and are not assumed linguistic semantic roles",
            ],
        }

    def analyze_instance(self, event_id: str, concept_id: str) -> dict:
        """Compare a held-out event against one explicitly selected concept."""
        event = next((x for x in self.archive.events if x.event_id == event_id), None)
        if event is None:
            return {"status": "UNKNOWN_EVENT", "event_id": event_id}
        members = [
            x.event_id for x in self.archive.events
            if concept_id in self.archive.event_concept_candidates(x.event_id)
            and x.event_id != event_id
        ]
        if not members:
            return {
                "status": "INSUFFICIENT_CONCEPT_EVIDENCE",
                "event_id": event_id, "concept_id": concept_id,
            }
        prototype = self.fit()
        concept = next(
            (x for x in prototype["concepts"] if x["concept_id"] == concept_id), None
        )
        if concept is None:
            return {
                "status": "UNKNOWN_CONCEPT",
                "event_id": event_id, "concept_id": concept_id,
            }
        current: dict[str, set[str]] = defaultdict(set)
        for row in self.archive.features:
            if row.event_id == event_id:
                current[row.feature_key].add(row.feature_value)
        comparisons = []
        for feature in concept["features"]:
            key = feature["feature_key"]
            values = sorted(current.get(key, set()))
            if len(values) > 1:
                status = "CONFLICTING_INSTANCE_EVIDENCE"
            elif not values:
                status = "UNKNOWN_IN_INSTANCE"
            elif feature["status"] == "INVARIANT_CANDIDATE":
                status = (
                    "MATCHES_INVARIANT_CANDIDATE"
                    if values == feature["observed_values"]
                    else "DEVIATES_FROM_INVARIANT_CANDIDATE"
                )
            elif feature["status"] == "VARIABLE_CANDIDATE":
                status = (
                    "VALUE_SEEN_IN_CONCEPT"
                    if values[0] in feature["observed_values"]
                    else "NOVEL_VALUE_FOR_CONCEPT"
                )
            else:
                status = "BASELINE_NOT_DECISIVE"
            comparisons.append({
                "feature_key": key, "instance_values": values,
                "baseline_status": feature["status"], "status": status,
            })
        return {
            "status": "HELD_OUT_FEATURE_COMPARISON",
            "event_id": event_id, "concept_id": concept_id,
            "comparison_event_ids": sorted(members),
            "comparisons": comparisons,
            "class_assignment": "NOT_PERFORMED",
        }
