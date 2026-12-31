"""Compositional feature prediction from independently grounded sentence traces."""
from collections import defaultdict


class CompositionalFeatureLearner:
    def __init__(self, language_archive, event_archive, min_distinct_events=2,
                 min_component_votes=2):
        if min_distinct_events < 2 or min_component_votes < 2:
            raise ValueError("minimum evidence thresholds must be at least 2")
        self.language_archive = language_archive
        self.event_archive = event_archive
        self.min_distinct_events = min_distinct_events
        self.min_component_votes = min_component_votes

    @staticmethod
    def _components(trace):
        left, center, right = (trace.get("left", {}), trace.get("center", {}),
                               trace.get("right", {}))
        if not all(isinstance(x, dict) for x in (left, center, right)):
            return None
        l, c, r = (left.get("surface", ""), center.get("surface", ""),
                   right.get("surface", ""))
        lg, rg = trace.get("left_gap", ""), trace.get("right_gap", "")
        if not all(isinstance(x, str) for x in (l, c, r, lg, rg)) or not all((l, c, r)):
            return None
        components = {"LEFT_SURFACE": l, "CENTER_SURFACE": c, "RIGHT_SURFACE": r}
        if lg:
            components["LEFT_GAP"] = lg
        if rg:
            components["RIGHT_GAP"] = rg
        return components

    def _grounded_rows(self, frame_report):
        observations = {x.observation_id for x in self.language_archive.observations}
        grounded = defaultdict(set)
        for link in self.language_archive.groundings:
            grounded[link.observation_id].add(link.event_id)
        concepts = {event.event_id: self.event_archive.event_concept_candidates(event.event_id)
                    for event in self.event_archive.events}
        features = defaultdict(lambda: defaultdict(set))
        for item in self.event_archive.features:
            features[item.event_id][item.feature_key].add(item.feature_value)
        traces = defaultdict(list)
        for trace in frame_report.get("trace_records", []):
            if isinstance(trace, dict):
                traces[trace.get("observation_id")].append(trace)
        source_by_observation = {
            item.observation_id: item.source_id
            for item in self.language_archive.observations
        }
        rows, rejected = [], defaultdict(int)
        for oid, event_ids in grounded.items():
            if oid not in observations:
                rejected["UNKNOWN_OBSERVATION"] += 1
                continue
            if len(event_ids) != 1:
                rejected["CONFLICTING_EVENT_GROUNDING"] += 1
                continue
            event_id = next(iter(event_ids))
            labels = concepts.get(event_id, ())
            if len(labels) != 1:
                rejected["MISSING_OR_CONFLICTING_CONCEPT"] += 1
                continue
            for trace in traces.get(oid, []):
                components = self._components(trace)
                if components is None:
                    continue
                for feature_key, values in features[event_id].items():
                    rows.append({"event_id": event_id, "concept_id": labels[0],
                                 "observation_id": oid, "source_group_id": source_by_observation[oid],
                                 "feature_key": feature_key, "values": set(values),
                                 "components": components})
        return rows, dict(sorted(rejected.items()))

    def _predict(self, rows, target):
        votes, support = defaultdict(int), {}
        for component, value in target["components"].items():
            by_event = defaultdict(set)
            for row in rows:
                if (row["concept_id"] == target["concept_id"]
                        and row["feature_key"] == target["feature_key"]
                        and row["components"].get(component) == value):
                    by_event[row["event_id"]].update(row["values"])
            clean = {event: next(iter(values)) for event, values in by_event.items()
                     if len(values) == 1}
            if len(clean) < self.min_distinct_events:
                continue
            counts = defaultdict(int)
            for feature_value in clean.values():
                counts[feature_value] += 1
            maximum = max(counts.values())
            winners = sorted(v for v, count in counts.items() if count == maximum)
            if len(winners) != 1:
                continue
            votes[winners[0]] += 1
            support[component] = {"distinct_event_count": len(clean),
                                  "predicted_value": winners[0],
                                  "training_event_ids": sorted(clean)}
        if len(support) < self.min_component_votes:
            return {"status": "INSUFFICIENT_COMPONENT_EVIDENCE", "predicted_values": [],
                    "component_evidence": support}
        maximum = max(votes.values())
        winners = sorted(v for v, count in votes.items() if count == maximum)
        if len(winners) != 1 or votes[winners[0]] * 2 <= len(support):
            return {"status": "COMPONENT_VOTE_CONFLICT", "predicted_values": [],
                    "component_evidence": support}
        return {"status": "PREDICTION_AVAILABLE", "predicted_values": winners,
                "component_evidence": support}

    def evaluate_leave_one_source_group_out(self, frame_report):
        """Hold out every observation in one declared source/dialogue group.

        Events touched by the held-out group are also excluded from training,
        even if another observation of that event appears under a different
        source ID. This prevents event-level leakage across source boundaries.
        The caller must set LanguageObservation.source_id to the intended
        independent grouping unit (for example, a dialogue/session ID).
        """
        rows, rejected = self._grounded_rows(frame_report)
        source_groups = sorted({row["source_group_id"] for row in rows})
        predictions = []
        group_summaries = []
        for source_group_id in source_groups:
            targets = [row for row in rows if row["source_group_id"] == source_group_id]
            held_out_event_ids = {row["event_id"] for row in targets}
            training = [
                row for row in rows
                if row["source_group_id"] != source_group_id
                and row["event_id"] not in held_out_event_ids
            ]
            group_rows = []
            for target in targets:
                result = self._predict(training, target)
                actual = sorted(target["values"])
                if result["status"] == "PREDICTION_AVAILABLE":
                    status = ( "CONFLICTING_TARGET_EVIDENCE" if len(actual) != 1 else
                               "HELD_OUT_MATCH" if result["predicted_values"] == actual else
                               "HELD_OUT_MISMATCH")
                else:
                    status = result["status"]
                row = {
                    "source_group_id": source_group_id,
                    "target_event_id": target["event_id"],
                    "observation_id": target["observation_id"],
                    "concept_id": target["concept_id"],
                    "feature_key": target["feature_key"],
                    "components": target["components"],
                    "predicted_values": result["predicted_values"],
                    "observed_values": actual,
                    "status": status,
                    "component_evidence": result["component_evidence"],
                }
                group_rows.append(row)
                predictions.append(row)
            scored = [row for row in group_rows
                      if row["status"] in ("HELD_OUT_MATCH", "HELD_OUT_MISMATCH")]
            correct = sum(row["status"] == "HELD_OUT_MATCH" for row in scored)
            group_summaries.append({
                "source_group_id": source_group_id,
                "held_out_event_ids": sorted(held_out_event_ids),
                "training_event_ids": sorted({row["event_id"] for row in training}),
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
            "status": "SOURCE_GROUP_HELD_OUT_COMPOSITIONAL_FEATURE_EVALUATION",
            "source_group_count": len(source_groups),
            "prediction_count": len(predictions),
            "scored_prediction_count": len(scored),
            "correct_count": correct,
            "incorrect_count": len(scored) - correct,
            "accuracy": correct / len(scored) if scored else None,
            "abstention_count": len(predictions) - len(scored),
            "rejected_observations": rejected,
            "source_groups": group_summaries,
            "predictions": predictions,
            "limitations": [
                "source_id must identify the independent dialogue, session, or document group",
                "events touched by the held-out group are excluded from training",
                "component voting remains an association baseline, not learned grammar or word meaning",
                "feature values and concept labels require independent evidence",
                "synthetic fixtures do not establish natural Chinese understanding",
            ],
        }

    def evaluate_leave_one_event_out(self, frame_report):
        rows, rejected = self._grounded_rows(frame_report)
        event_ids = sorted({row["event_id"] for row in rows})
        predictions = []
        for target_event in event_ids:
            training = [row for row in rows if row["event_id"] != target_event]
            for target in (row for row in rows if row["event_id"] == target_event):
                result = self._predict(training, target)
                actual = sorted(target["values"])
                if result["status"] == "PREDICTION_AVAILABLE":
                    status = ("CONFLICTING_TARGET_EVIDENCE" if len(actual) != 1 else
                              "HELD_OUT_MATCH" if result["predicted_values"] == actual else
                              "HELD_OUT_MISMATCH")
                else:
                    status = result["status"]
                predictions.append({
                    "target_event_id": target_event, "observation_id": target["observation_id"],
                    "concept_id": target["concept_id"], "feature_key": target["feature_key"],
                    "components": target["components"], "predicted_values": result["predicted_values"],
                    "observed_values": actual, "status": status,
                    "component_evidence": result["component_evidence"]})
        scored = [x for x in predictions if x["status"] in ("HELD_OUT_MATCH", "HELD_OUT_MISMATCH")]
        correct = sum(x["status"] == "HELD_OUT_MATCH" for x in scored)
        return {
            "status": "LEAVE_ONE_EVENT_OUT_COMPOSITIONAL_FEATURE_EVALUATION",
            "prediction_count": len(predictions), "scored_prediction_count": len(scored),
            "correct_count": correct, "incorrect_count": len(scored) - correct,
            "accuracy": correct / len(scored) if scored else None,
            "abstention_count": len(predictions) - len(scored),
            "rejected_observations": rejected, "predictions": predictions,
            "limitations": [
                "component voting is a compositional association baseline, not a learned grammar",
                "all feature values and concept labels require independent evidence",
                "event-held-out evaluation does not prevent dependence within a source or dialogue",
                "synthetic fixtures do not establish natural Chinese understanding"]}
