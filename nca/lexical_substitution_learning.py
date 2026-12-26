"""Evidence-bounded lexical substitution diagnostics."""
from collections import defaultdict
from fractions import Fraction

from nca.event_experience import EventExperienceArchive
from nca.event_grounding import EventGroundingArchive


class LexicalSubstitutionLearner:
    def __init__(self, language_archive: EventGroundingArchive,
                 event_archive: EventExperienceArchive,
                 min_distinct_events: int = 2) -> None:
        if min_distinct_events < 2:
            raise ValueError("min_distinct_events must be at least 2")
        self.language_archive = language_archive
        self.event_archive = event_archive
        self.min_distinct_events = min_distinct_events

    def fit(self, frame_report: dict) -> dict:
        traces = frame_report.get("trace_records", [])
        if not isinstance(traces, list):
            raise ValueError("frame_report trace_records must be a list")
        observations = {o.observation_id: o for o in self.language_archive.observations}
        concepts = {
            e.event_id: self.event_archive.event_concept_candidates(e.event_id)
            for e in self.event_archive.events
        }
        features = defaultdict(list)
        for item in self.event_archive.features:
            features[item.event_id].append(item)
        grounded = defaultdict(set)
        for link in self.language_archive.groundings:
            grounded[link.observation_id].add(link.event_id)

        groups = defaultdict(lambda: defaultdict(dict))
        rejected = defaultdict(set)
        for oid, event_ids in grounded.items():
            if oid not in observations:
                rejected["UNKNOWN_OBSERVATION"].add(oid)
                continue
            if len(event_ids) != 1:
                rejected["CONFLICTING_EVENT_GROUNDING"].add(oid)
                continue
            event_id = next(iter(event_ids))
            concept_ids = concepts.get(event_id, ())
            if len(concept_ids) != 1:
                rejected["MISSING_OR_CONFLICTING_CONCEPT_ADJUDICATION"].add(oid)
                continue
            concept_id = concept_ids[0]
            for trace in traces:
                if not isinstance(trace, dict) or trace.get("observation_id") != oid:
                    continue
                left, center, right = (
                    trace.get("left", {}), trace.get("center", {}), trace.get("right", {})
                )
                if not all(isinstance(part, dict) for part in (left, center, right)):
                    continue
                c = center.get("surface", "")
                lg, rg = trace.get("left_gap", ""), trace.get("right_gap", "")
                slots = (
                    ("LEFT_CANDIDATE", left.get("surface", ""), (c, lg, rg)),
                    ("CENTER_CANDIDATE", c, (lg, rg)),
                    ("RIGHT_CANDIDATE", right.get("surface", ""), (c, lg, rg)),
                )
                for slot, surface, context in slots:
                    if not isinstance(surface, str) or not surface:
                        continue
                    for feature in features.get(event_id, ()):
                        key = (concept_id, feature.feature_key, slot, context)
                        row = groups[key][surface].setdefault(event_id, {
                            "observation_id": oid, "values": set(),
                            "evidence_ids": set(), "sources": set(),
                        })
                        row["values"].add(feature.feature_value)
                        row["evidence_ids"].add(feature.evidence_id)
                        row["sources"].add(feature.evidence_source_id)

        comparisons = []
        for (concept_id, feature_key, slot, context), surfaces in sorted(
            groups.items(), key=lambda pair: repr(pair[0])
        ):
            candidates, signatures = [], []
            eligible = True
            for surface, events in sorted(surfaces.items()):
                counts, conflicts, evidence = defaultdict(int), {}, []
                for event_id, row in sorted(events.items()):
                    values = sorted(row["values"])
                    if len(values) != 1:
                        conflicts[event_id] = values
                    for value in values:
                        counts[value] += 1
                    evidence.append({
                        "event_id": event_id, "observation_id": row["observation_id"],
                        "feature_values": values,
                        "evidence_ids": sorted(row["evidence_ids"]),
                        "evidence_sources": sorted(row["sources"]),
                    })
                total = sum(counts.values())
                signatures.append(tuple((v, Fraction(counts[v], total)) for v in sorted(counts)) if total else ())
                if len(events) < self.min_distinct_events or conflicts or not counts:
                    eligible = False
                candidates.append({
                    "candidate_surface": surface,
                    "distinct_event_count": len(events),
                    "feature_value_event_counts": dict(sorted(counts.items())),
                    "conflicts_by_event": conflicts,
                    "supporting_event_ids": sorted(events),
                    "evidence": evidence,
                })
            if len(candidates) < 2:
                status = "ONLY_ONE_OBSERVED_SUBSTITUTION"
            elif not eligible:
                status = "INSUFFICIENT_OR_CONFLICTING_SUBSTITUTION_EVIDENCE"
            elif len(set(signatures)) == 1:
                status = "SUBSTITUTION_DISTRIBUTION_STABLE_CANDIDATE"
            else:
                status = "SUBSTITUTION_DISTRIBUTION_DIFFERS"
            comparisons.append({
                "concept_id": concept_id, "feature_key": feature_key,
                "slot": slot, "construction_context": list(context),
                "candidate_count": len(candidates), "candidates": candidates,
                "status": status,
                "interpretation": "GROUNDED_LEXICAL_SUBSTITUTION_ASSOCIATION",
            })
        return {
            "status": "EVIDENCE_BOUNDED_LEXICAL_SUBSTITUTION_DIAGNOSTICS",
            "comparison_count": len(comparisons), "comparisons": comparisons,
            "rejected_observation_ids": {
                key: sorted(value) for key, value in sorted(rejected.items())
            },
            "limitations": [
                "candidate spans are not guaranteed words",
                "slot equivalence is structural and does not establish grammatical function",
                "feature differences are associations, not causal lexical meanings",
                "all event features and concept labels require independent evidence",
                "held-out candidate surfaces are not assigned meanings by this report",
            ],
        }
