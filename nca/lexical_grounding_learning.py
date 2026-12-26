"""Evidence-bounded lexical grounding hypotheses from language and event experience.

This learner asks whether an observed candidate span, in a particular structural
context, is associated with independently observed event features. Associations
are hypotheses, not word meanings, POS tags, or semantic-role assignments.
"""
from __future__ import annotations

from collections import defaultdict

from nca.event_experience import EventExperienceArchive
from nca.event_grounding import EventGroundingArchive


class LexicalGroundingLearner:
    def __init__(
        self,
        language_archive: EventGroundingArchive,
        event_archive: EventExperienceArchive,
        min_distinct_events: int = 2,
    ) -> None:
        if min_distinct_events < 2:
            raise ValueError("min_distinct_events must be at least 2")
        self.language_archive = language_archive
        self.event_archive = event_archive
        self.min_distinct_events = min_distinct_events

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
        event_features = defaultdict(list)
        for evidence in self.event_archive.features:
            event_features[evidence.event_id].append(evidence)
        concept_event_ids = defaultdict(set)
        for event_id, concept_ids in event_to_concepts.items():
            if len(concept_ids) == 1:
                concept_event_ids[concept_ids[0]].add(event_id)

        event_ids_by_observation = defaultdict(set)
        for grounding in self.language_archive.groundings:
            event_ids_by_observation[grounding.observation_id].add(grounding.event_id)

        # A group is a candidate surface in a structural context, conditioned on
        # an independently adjudicated event concept and observed feature key.
        groups = defaultdict(list)
        rejected = defaultdict(set)
        grounded_count = 0
        for observation_id, event_ids in event_ids_by_observation.items():
            if observation_id not in observations:
                rejected["UNKNOWN_OBSERVATION"].add(observation_id)
                continue
            if len(event_ids) != 1:
                rejected["CONFLICTING_EVENT_GROUNDING"].add(observation_id)
                continue
            event_id = next(iter(event_ids))
            concepts = event_to_concepts.get(event_id, ())
            if len(concepts) != 1:
                rejected["MISSING_OR_CONFLICTING_CONCEPT_ADJUDICATION"].add(
                    observation_id
                )
                continue
            grounded_count += 1
            for trace in traces:
                if not isinstance(trace, dict) or trace.get("observation_id") != observation_id:
                    continue
                left, center, right = (
                    trace.get("left", {}), trace.get("center", {}), trace.get("right", {})
                )
                if not all(isinstance(x, dict) for x in (left, center, right)):
                    continue
                center_surface = center.get("surface", "")
                left_gap = trace.get("left_gap", "")
                right_gap = trace.get("right_gap", "")
                slots = (
                    ("LEFT_CANDIDATE", left.get("surface", ""),
                     ("LEFT_CANDIDATE", center_surface, left_gap, right_gap)),
                    ("CENTER_CANDIDATE", center_surface,
                     ("CENTER_CANDIDATE", left_gap, right_gap)),
                    ("RIGHT_CANDIDATE", right.get("surface", ""),
                     ("RIGHT_CANDIDATE", center_surface, left_gap, right_gap)),
                )
                for slot, surface, context in slots:
                    if not isinstance(surface, str) or not surface:
                        continue
                    for feature in event_features.get(event_id, ()):
                        key = (
                            concepts[0], feature.feature_key, surface, context,
                        )
                        groups[key].append({
                            "event_id": event_id,
                            "observation_id": observation_id,
                            "feature_value": feature.feature_value,
                            "evidence_id": feature.evidence_id,
                            "evidence_kind": feature.evidence_kind,
                            "evidence_source_id": feature.evidence_source_id,
                            "slot": slot,
                            "raw_text": observations[observation_id].raw_text,
                        })

        hypotheses = []
        for (concept_id, feature_key, surface, context), rows in sorted(
            groups.items(), key=lambda item: repr(item[0])
        ):
            per_event = defaultdict(set)
            evidence_rows = {}
            for row in rows:
                per_event[row["event_id"]].add(row["feature_value"])
                evidence_rows[row["evidence_id"]] = row
            conflicts = {
                event_id: sorted(values)
                for event_id, values in per_event.items() if len(values) > 1
            }
            value_counts = defaultdict(set)
            for event_id, values in per_event.items():
                for value in values:
                    value_counts[value].add(event_id)
            ordered_counts = {
                value: len(event_ids) for value, event_ids in sorted(value_counts.items())
            }
            distinct_events = sorted(per_event)
            eligible_events = sorted(concept_event_ids[concept_id])
            missing_feature_events = sorted(set(eligible_events) - set(distinct_events))
            coverage_count = len(distinct_events)
            coverage_total = len(eligible_events)
            coverage_ratio = (
                coverage_count / coverage_total if coverage_total else 0.0
            )
            if conflicts:
                status = "CONFLICTING_FEATURE_EVIDENCE"
            elif len(distinct_events) < self.min_distinct_events:
                status = "INSUFFICIENT_CROSS_EVENT_EVIDENCE"
            elif len(ordered_counts) == 1:
                status = "STABLE_FEATURE_ASSOCIATION_CANDIDATE"
            else:
                status = "CONTEXTUAL_OR_POLYSEMOUS_ASSOCIATION_CANDIDATE"
            hypotheses.append({
                "concept_id": concept_id,
                "feature_key": feature_key,
                "candidate_surface": surface,
                "structural_context": list(context),
                "slot": rows[0]["slot"],
                "distinct_event_count": len(distinct_events),
                "supporting_event_ids": distinct_events,
                "eligible_concept_event_count": coverage_total,
                "feature_observed_event_count": coverage_count,
                "missing_feature_event_ids": missing_feature_events,
                "feature_coverage_ratio": coverage_ratio,
                "feature_coverage_status": (
                    "COMPLETE_CONCEPT_FEATURE_COVERAGE"
                    if not missing_feature_events
                    else "INCOMPLETE_CONCEPT_FEATURE_COVERAGE"
                ),
                "observed_feature_value_event_counts": ordered_counts,
                "conflicts_by_event": conflicts,
                "status": status,
                "evidence": [
                    {
                        "evidence_id": row["evidence_id"],
                        "event_id": row["event_id"],
                        "observation_id": row["observation_id"],
                        "feature_value": row["feature_value"],
                        "evidence_kind": row["evidence_kind"],
                        "evidence_source_id": row["evidence_source_id"],
                        "raw_text": row["raw_text"],
                    }
                    for row in sorted(
                        evidence_rows.values(),
                        key=lambda x: (x["event_id"], x["evidence_id"]),
                    )
                ],
                "interpretation": "GROUNDED_ASSOCIATION_HYPOTHESIS",
            })

        return {
            "status": "EVIDENCE_BOUNDED_LEXICAL_GROUNDING_HYPOTHESES",
            "grounded_observation_count": grounded_count,
            "hypothesis_count": len(hypotheses),
            "hypotheses": hypotheses,
            "rejected_observation_ids": {
                key: sorted(values) for key, values in sorted(rejected.items())
            },
            "limitations": [
                "candidate spans are not guaranteed words or morphemes",
                "feature association is correlation, not lexical meaning or causation",
                "coverage is measured against all independently adjudicated events in the concept",
                "a stable association with incomplete feature coverage remains provisional",
                "structural context is retained; no unrestricted context-free meaning is inferred",
                "feature values and event concepts require independent evidence",
                "no POS, semantic-role, negation-scope or truth-condition assignment",
            ],
        }
