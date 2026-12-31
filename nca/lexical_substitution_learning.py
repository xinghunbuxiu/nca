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


    def evaluate_leave_one_event_out(self, frame_report: dict) -> dict:
        """Test lexical-feature transfer while excluding each target event from training."""
        traces = frame_report.get("trace_records", [])
        observations = self.language_archive.observations
        groundings = self.language_archive.groundings
        events = self.event_archive.events
        features = self.event_archive.features
        adjudications = self.event_archive.adjudications

        observation_by_id = {item.observation_id: item for item in observations}
        event_by_id = {item.event_id: item for item in events}
        event_concepts = {
            event_id: self.event_archive.event_concept_candidates(event_id)
            for event_id in event_by_id
        }
        grounded = defaultdict(set)
        for link in groundings:
            grounded[link.observation_id].add(link.event_id)

        trace_by_observation = defaultdict(list)
        for trace in traces:
            if isinstance(trace, dict) and trace.get("observation_id") in observation_by_id:
                trace_by_observation[trace["observation_id"]].append(trace)

        rows = []
        abstentions = defaultdict(int)
        for target_event_id in sorted(event_by_id):
            target_observations = sorted(
                oid for oid, event_ids in grounded.items()
                if event_ids == {target_event_id}
            )
            concept_ids = event_concepts.get(target_event_id, ())
            if len(concept_ids) != 1 or not target_observations:
                abstentions["TARGET_WITHOUT_UNIQUE_GROUNDING_OR_CONCEPT"] += 1
                continue
            concept_id = concept_ids[0]

            train_observations = [
                item for item in observations
                if grounded.get(item.observation_id, set()).isdisjoint({target_event_id})
            ]
            train_groundings = [
                item for item in groundings
                if item.event_id != target_event_id
                and item.observation_id in {o.observation_id for o in train_observations}
            ]
            train_events = [item for item in events if item.event_id != target_event_id]
            train_event_ids = {item.event_id for item in train_events}
            train_archive = EventExperienceArchive(
                events=train_events,
                features=[item for item in features if item.event_id in train_event_ids],
                adjudications=[item for item in adjudications if item.event_id in train_event_ids],
            )
            train_language = EventGroundingArchive(
                observations=train_observations,
                groundings=train_groundings,
            )
            train_traces = [
                trace for oid in {o.observation_id for o in train_observations}
                for trace in trace_by_observation.get(oid, ())
            ]
            trained = LexicalSubstitutionLearner(
                train_language, train_archive, self.min_distinct_events
            ).fit({"trace_records": train_traces})

            comparisons = {
                (item["concept_id"], item["feature_key"], item["slot"],
                 tuple(item["construction_context"]), candidate["candidate_surface"]): candidate
                for item in trained["comparisons"]
                for candidate in item["candidates"]
            }
            target_features = [item for item in features if item.event_id == target_event_id]
            target_feature_values = defaultdict(set)
            for item in target_features:
                target_feature_values[item.feature_key].add(item.feature_value)

            for oid in target_observations:
                for trace in trace_by_observation.get(oid, ()):
                    left, center, right = (
                        trace.get("left", {}), trace.get("center", {}), trace.get("right", {})
                    )
                    if not all(isinstance(part, dict) for part in (left, center, right)):
                        continue
                    center_surface = center.get("surface", "")
                    left_gap, right_gap = trace.get("left_gap", ""), trace.get("right_gap", "")
                    slots = (
                        ("LEFT_CANDIDATE", left.get("surface", ""),
                         (center_surface, left_gap, right_gap)),
                        ("CENTER_CANDIDATE", center_surface, (left_gap, right_gap)),
                        ("RIGHT_CANDIDATE", right.get("surface", ""),
                         (center_surface, left_gap, right_gap)),
                    )
                    for slot, surface, context in slots:
                        if not isinstance(surface, str) or not surface:
                            continue
                        for feature_key, actual_values in target_feature_values.items():
                            key = (concept_id, feature_key, slot, tuple(context), surface)
                            candidate = comparisons.get(key)
                            if candidate is None:
                                status, predicted = "UNSEEN_CANDIDATE_OR_CONTEXT", []
                            elif candidate["distinct_event_count"] < self.min_distinct_events:
                                status, predicted = "INSUFFICIENT_TRAINING_EVENTS", []
                            elif candidate["conflicts_by_event"]:
                                status, predicted = "CONFLICTING_TRAINING_EVIDENCE", []
                            else:
                                counts = candidate["feature_value_event_counts"]
                                maximum = max(counts.values())
                                winners = sorted(value for value, count in counts.items()
                                                 if count == maximum)
                                if len(winners) != 1:
                                    status, predicted = "AMBIGUOUS_PREDICTION", []
                                else:
                                    predicted = winners
                                    status = (
                                        "HELD_OUT_MATCH" if actual_values == set(predicted)
                                        else "HELD_OUT_MISMATCH"
                                    ) if len(actual_values) == 1 else "CONFLICTING_TARGET_EVIDENCE"
                            rows.append({
                                "target_event_id": target_event_id,
                                "observation_id": oid,
                                "concept_id": concept_id,
                                "feature_key": feature_key,
                                "slot": slot,
                                "candidate_surface": surface,
                                "construction_context": list(context),
                                "predicted_values": predicted,
                                "observed_values": sorted(actual_values),
                                "status": status,
                                "training_event_ids": (
                                    candidate["supporting_event_ids"] if candidate else []
                                ),
                            })

        scored = [row for row in rows if row["status"] in {
            "HELD_OUT_MATCH", "HELD_OUT_MISMATCH"
        }]
        return {
            "status": "LEAVE_ONE_EVENT_OUT_LEXICAL_TRANSFER_EVALUATION",
            "prediction_count": len(rows),
            "scored_prediction_count": len(scored),
            "correct_count": sum(row["status"] == "HELD_OUT_MATCH" for row in scored),
            "incorrect_count": sum(row["status"] == "HELD_OUT_MISMATCH" for row in scored),
            "accuracy": (
                sum(row["status"] == "HELD_OUT_MATCH" for row in scored) / len(scored)
                if scored else None
            ),
            "abstention_count": len(rows) - len(scored),
            "abstentions_by_reason": dict(sorted(abstentions.items())),
            "predictions": rows,
            "limitations": [
                "leave-one-event-out evaluation uses synthetic or supplied grounded labels",
                "prediction is a majority feature-value association, not word meaning",
                "events from the same source or dialogue may still be dependent",
                "candidate spans are not guaranteed words or grammatical units",
            ],
        }

    def evaluate_leave_one_source_group_out(self, frame_report: dict) -> dict:
        """Evaluate lexical-feature transfer with whole source groups held out.

        Every event mentioned by a held-out source group is removed from
        training, including its observations under other source IDs.
        source_id must denote an independent dialogue/session/document group.
        """
        traces = frame_report.get("trace_records", [])
        observations = list(self.language_archive.observations)
        groundings = list(self.language_archive.groundings)
        events = list(self.event_archive.events)
        features = list(self.event_archive.features)
        adjudications = list(self.event_archive.adjudications)
        observation_by_id = {item.observation_id: item for item in observations}
        grounded = defaultdict(set)
        for link in groundings:
            grounded[link.observation_id].add(link.event_id)
        concept_by_event = {
            item.event_id: self.event_archive.event_concept_candidates(item.event_id)
            for item in events
        }
        traces_by_observation = defaultdict(list)
        for trace in traces:
            if isinstance(trace, dict) and trace.get("observation_id") in observation_by_id:
                traces_by_observation[trace["observation_id"]].append(trace)

        source_groups = sorted({item.source_id for item in observations})
        predictions, group_summaries = [], []
        rejected = defaultdict(int)
        for source_group_id in source_groups:
            target_observations = [
                item for item in observations if item.source_id == source_group_id
            ]
            held_out_event_ids = {
                event_id for item in target_observations
                for event_id in grounded.get(item.observation_id, set())
            }
            train_observations = [
                item for item in observations
                if item.source_id != source_group_id
                and grounded.get(item.observation_id, set()).isdisjoint(held_out_event_ids)
            ]
            train_observation_ids = {item.observation_id for item in train_observations}
            train_groundings = [
                link for link in groundings
                if link.observation_id in train_observation_ids
                and link.event_id not in held_out_event_ids
            ]
            train_event_ids = {
                link.event_id for link in train_groundings
            }
            train_events = [item for item in events if item.event_id in train_event_ids]
            train_archive = EventExperienceArchive(
                events=train_events,
                features=[item for item in features if item.event_id in train_event_ids],
                adjudications=[item for item in adjudications if item.event_id in train_event_ids],
            )
            train_language = EventGroundingArchive(
                observations=train_observations, groundings=train_groundings
            )
            train_traces = [
                trace for oid in train_observation_ids
                for trace in traces_by_observation.get(oid, ())
            ]
            trained = LexicalSubstitutionLearner(
                train_language, train_archive, self.min_distinct_events
            ).fit({"trace_records": train_traces})
            candidates = {
                (item["concept_id"], item["feature_key"], item["slot"],
                 tuple(item["construction_context"]), candidate["candidate_surface"]): candidate
                for item in trained["comparisons"]
                for candidate in item["candidates"]
            }

            group_rows = []
            for observation in target_observations:
                event_ids = grounded.get(observation.observation_id, set())
                if len(event_ids) != 1:
                    rejected["CONFLICTING_OR_MISSING_TARGET_GROUNDING"] += 1
                    continue
                event_id = next(iter(event_ids))
                concept_ids = concept_by_event.get(event_id, ())
                if len(concept_ids) != 1:
                    rejected["MISSING_OR_CONFLICTING_TARGET_CONCEPT"] += 1
                    continue
                concept_id = concept_ids[0]
                target_features = defaultdict(set)
                for feature in features:
                    if feature.event_id == event_id:
                        target_features[feature.feature_key].add(feature.feature_value)
                for trace in traces_by_observation.get(observation.observation_id, ()):
                    left, center, right = (
                        trace.get("left", {}), trace.get("center", {}), trace.get("right", {})
                    )
                    if not all(isinstance(part, dict) for part in (left, center, right)):
                        continue
                    center_surface = center.get("surface", "")
                    left_gap, right_gap = trace.get("left_gap", ""), trace.get("right_gap", "")
                    slots = (
                        ("LEFT_CANDIDATE", left.get("surface", ""),
                         (center_surface, left_gap, right_gap)),
                        ("CENTER_CANDIDATE", center_surface, (left_gap, right_gap)),
                        ("RIGHT_CANDIDATE", right.get("surface", ""),
                         (center_surface, left_gap, right_gap)),
                    )
                    for slot, surface, context in slots:
                        if not isinstance(surface, str) or not surface:
                            continue
                        for feature_key, actual_values in target_features.items():
                            candidate = candidates.get(
                                (concept_id, feature_key, slot, tuple(context), surface)
                            )
                            if candidate is None:
                                status, predicted = "UNSEEN_CANDIDATE_OR_CONTEXT", []
                                support_ids = []
                            elif candidate["distinct_event_count"] < self.min_distinct_events:
                                status, predicted = "INSUFFICIENT_TRAINING_EVENTS", []
                                support_ids = candidate["supporting_event_ids"]
                            elif candidate["conflicts_by_event"]:
                                status, predicted = "CONFLICTING_TRAINING_EVIDENCE", []
                                support_ids = candidate["supporting_event_ids"]
                            else:
                                counts = candidate["feature_value_event_counts"]
                                maximum = max(counts.values())
                                winners = sorted(value for value, count in counts.items()
                                                 if count == maximum)
                                support_ids = candidate["supporting_event_ids"]
                                if len(winners) != 1:
                                    status, predicted = "AMBIGUOUS_PREDICTION", []
                                else:
                                    predicted = winners
                                    status = (
                                        "CONFLICTING_TARGET_EVIDENCE" if len(actual_values) != 1
                                        else "HELD_OUT_MATCH" if actual_values == set(predicted)
                                        else "HELD_OUT_MISMATCH"
                                    )
                            row = {
                                "source_group_id": source_group_id,
                                "target_event_id": event_id,
                                "observation_id": observation.observation_id,
                                "concept_id": concept_id,
                                "feature_key": feature_key,
                                "slot": slot,
                                "candidate_surface": surface,
                                "construction_context": list(context),
                                "predicted_values": predicted,
                                "observed_values": sorted(actual_values),
                                "status": status,
                                "training_event_ids": support_ids,
                            }
                            group_rows.append(row)
                            predictions.append(row)
            scored = [row for row in group_rows
                      if row["status"] in ("HELD_OUT_MATCH", "HELD_OUT_MISMATCH")]
            correct = sum(row["status"] == "HELD_OUT_MATCH" for row in scored)
            group_summaries.append({
                "source_group_id": source_group_id,
                "held_out_event_ids": sorted(held_out_event_ids),
                "training_event_ids": sorted(train_event_ids),
                "prediction_count": len(group_rows),
                "scored_prediction_count": len(scored),
                "correct_count": correct,
                "incorrect_count": len(scored) - correct,
                "accuracy": correct / len(scored) if scored else None,
                "abstention_count": len(group_rows) - len(scored),
            })
        scored = [row for row in predictions
                  if row["status"] in ("HELD_OUT_MATCH", "HELD_OUT_MISMATCH")]
        correct = sum(row["status"] == "HELD_OUT_MATCH" for row in scored)
        return {
            "status": "SOURCE_GROUP_HELD_OUT_LEXICAL_TRANSFER_EVALUATION",
            "source_group_count": len(source_groups),
            "prediction_count": len(predictions),
            "scored_prediction_count": len(scored),
            "correct_count": correct,
            "incorrect_count": len(scored) - correct,
            "accuracy": correct / len(scored) if scored else None,
            "abstention_count": len(predictions) - len(scored),
            "rejected_targets_by_reason": dict(sorted(rejected.items())),
            "source_groups": group_summaries,
            "predictions": predictions,
            "limitations": [
                "source_id must identify the independent dialogue, session, or document group",
                "all events touched by a held-out group are excluded from training",
                "prediction is majority feature association, not lexical meaning",
                "candidate spans are not guaranteed words",
                "independent feature and concept adjudication remains required",
            ],
        }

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
