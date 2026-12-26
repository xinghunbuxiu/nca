"""Link observed construction frames to independently grounded event concepts.

This layer learns associations between structural expression patterns and
externally adjudicated event concepts. It does not infer event identity,
paraphrase, roles, or truth conditions from a frame.
"""
from __future__ import annotations

from collections import defaultdict

from nca.event_experience import EventExperienceArchive
from nca.event_grounding import EventGroundingArchive


class GroundedConstructionLearner:
    def __init__(
        self,
        language_archive: EventGroundingArchive,
        event_archive: EventExperienceArchive,
    ) -> None:
        self.language_archive = language_archive
        self.event_archive = event_archive

    def fit(self, frame_report: dict) -> dict:
        if not isinstance(frame_report, dict):
            raise TypeError("frame_report must be a mapping")
        traces = frame_report.get("trace_records", [])
        if not isinstance(traces, list):
            raise ValueError("frame_report trace_records must be a list")

        observations = {x.observation_id: x for x in self.language_archive.observations}
        event_to_concepts = {
            event.event_id: self.event_archive.event_concept_candidates(event.event_id)
            for event in self.event_archive.events
        }
        grounded: dict[str, tuple[str, str]] = {}
        rejected = defaultdict(list)
        grounding_by_observation = defaultdict(set)
        for row in self.language_archive.groundings:
            grounding_by_observation[row.observation_id].add(row.event_id)

        for observation_id, event_ids in grounding_by_observation.items():
            if observation_id not in observations:
                rejected["UNKNOWN_OBSERVATION"].append(observation_id)
                continue
            if len(event_ids) != 1:
                rejected["CONFLICTING_EVENT_GROUNDING"].append(observation_id)
                continue
            event_id = next(iter(event_ids))
            concepts = event_to_concepts.get(event_id, ())
            if len(concepts) != 1:
                rejected["MISSING_OR_CONFLICTING_CONCEPT_ADJUDICATION"].append(
                    observation_id
                )
                continue
            grounded[observation_id] = (event_id, concepts[0])

        by_concept = defaultdict(lambda: defaultdict(list))
        for trace in traces:
            if not isinstance(trace, dict):
                continue
            observation_id = trace.get("observation_id")
            if observation_id not in grounded:
                continue
            event_id, concept_id = grounded[observation_id]
            left = trace.get("left", {})
            center = trace.get("center", {})
            right = trace.get("right", {})
            if not all(isinstance(x, dict) for x in (left, center, right)):
                continue
            signature = (
                center.get("surface", ""),
                trace.get("left_gap", ""),
                trace.get("right_gap", ""),
            )
            if not signature[0]:
                continue
            by_concept[concept_id][signature].append({
                "observation_id": observation_id,
                "event_id": event_id,
                "left_surface": left.get("surface", ""),
                "center_surface": signature[0],
                "right_surface": right.get("surface", ""),
                "left_gap": signature[1],
                "right_gap": signature[2],
                "raw_text": observations[observation_id].raw_text,
            })

        concepts = []
        for concept_id, signatures in sorted(by_concept.items()):
            constructions = []
            for (center, left_gap, right_gap), rows in sorted(signatures.items()):
                distinct_events = sorted({x["event_id"] for x in rows})
                constructions.append({
                    "center_candidate": center,
                    "left_gap": left_gap,
                    "right_gap": right_gap,
                    "distinct_event_instance_count": len(distinct_events),
                    "supporting_event_ids": distinct_events,
                    "supporting_observation_ids": sorted({
                        x["observation_id"] for x in rows
                    }),
                    "observed_slot_fillings": [
                        {
                            "left_surface": x["left_surface"],
                            "right_surface": x["right_surface"],
                            "observation_id": x["observation_id"],
                            "event_id": x["event_id"],
                        }
                        for x in sorted(
                            rows,
                            key=lambda x: (x["observation_id"], x["left_surface"],
                                           x["right_surface"]),
                        )
                    ],
                    "status": (
                        "CROSS_INSTANCE_GROUNDED_CONSTRUCTION"
                        if len(distinct_events) >= 2
                        else "SINGLE_INSTANCE_GROUNDED_OBSERVATION"
                    ),
                    "semantic_roles": "NOT_ASSIGNED",
                })
            concepts.append({
                "concept_id": concept_id,
                "construction_count": len(constructions),
                "constructions": constructions,
                "interpretation": "OBSERVED_FORM_TO_GROUNDED_EVENT_ASSOCIATION",
            })

        return {
            "status": "GROUNDED_CONSTRUCTION_ASSOCIATIONS",
            "grounded_observation_count": len(grounded),
            "concept_count": len(concepts),
            "concepts": concepts,
            "rejected_observation_ids": {
                key: sorted(values) for key, values in sorted(rejected.items())
            },
            "limitations": [
                "event concept labels and expression-to-event links require independent evidence",
                "recurring form association is not proof of paraphrase or semantic equivalence",
                "center candidates are not presumed verbs or predicates",
                "no subject/object, agent/patient, negation, degree or truth-condition inference",
            ],
        }
