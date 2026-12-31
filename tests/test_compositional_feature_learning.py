import unittest

from nca.compositional_feature_learning import CompositionalFeatureLearner
from nca.event_experience import (EventConceptAdjudication, EventExperienceArchive,
                                  EventFeatureEvidence, EventInstance)
from nca.event_grounding import EventGrounding, EventGroundingArchive, LanguageObservation


class CompositionalFeatureLearnerTests(unittest.TestCase):
    def setUp(self):
        self.language, self.events, self.traces = EventGroundingArchive(), EventExperienceArchive(), []
        examples = [("甲", "乙", "positive")] * 3 + [("丙", "丁", "negative")] * 3
        for i, (left, right, outcome) in enumerate(examples):
            oid, eid = f"o{i}", f"e{i}"
            self.language.add_observation(LanguageObservation(oid, left + "喜欢" + right, f"dialog-{i}"))
            self.language.add_grounding(EventGrounding(f"g{i}", oid, eid, "EXTERNAL_OBSERVATION", f"ground-{i}"))
            self.events.add_event(EventInstance(eid, f"event-source-{i}"))
            self.events.adjudicate(EventConceptAdjudication(f"a{i}", eid, "preference", "USER_CONFIRMED", f"review-{i}"))
            self.events.add_feature(EventFeatureEvidence(f"f{i}", eid, "outcome", outcome, "TASK_OUTCOME", f"task-{i}"))
            self.traces.append({"observation_id": oid, "left": {"surface": left},
                                "center": {"surface": "喜欢"}, "right": {"surface": right},
                                "left_gap": "", "right_gap": ""})
        self.learner = CompositionalFeatureLearner(self.language, self.events)

    def test_held_out_composition_uses_multiple_component_votes(self):
        report = self.learner.evaluate_leave_one_event_out({"trace_records": self.traces})
        self.assertEqual(report["scored_prediction_count"], 6)
        self.assertEqual(report["accuracy"], 1.0)
        for row in report["predictions"]:
            self.assertGreaterEqual(len(row["component_evidence"]), 2)
            for evidence in row["component_evidence"].values():
                self.assertNotIn(row["target_event_id"], evidence["training_event_ids"])

    def test_source_group_holdout_excludes_entire_dialogue_and_overlapping_events(self):
        # Each pair belongs to one dialogue. A held-out dialogue must not leak
        # through a second observation of one of its event IDs.
        grouped_language = EventGroundingArchive()
        for i, observation in enumerate(self.language.observations):
            group = "dialog-A" if i < 3 else "dialog-B"
            grouped_language.add_observation(LanguageObservation(
                observation.observation_id, observation.raw_text, group
            ))
        for grounding in self.language.groundings:
            grouped_language.add_grounding(grounding)
        # Add a second observation of event e0 under another source group.
        grouped_language.add_observation(LanguageObservation("o-extra", "甲喜欢乙", "dialog-B"))
        grouped_language.add_grounding(EventGrounding(
            "g-extra", "o-extra", "e0", "EXTERNAL_OBSERVATION", "ground-extra"
        ))
        self.language = grouped_language
        self.learner = CompositionalFeatureLearner(self.language, self.events)
        self.traces.append({
            "observation_id": "o-extra", "left": {"surface": "甲"},
            "center": {"surface": "喜欢"}, "right": {"surface": "乙"},
            "left_gap": "", "right_gap": "",
        })
        report = self.learner.evaluate_leave_one_source_group_out(
            {"trace_records": self.traces}
        )
        self.assertEqual(report["source_group_count"], 2)
        for group in report["source_groups"]:
            self.assertTrue(
                set(group["held_out_event_ids"]).isdisjoint(group["training_event_ids"])
            )
        for row in report["predictions"]:
            for evidence in row["component_evidence"].values():
                self.assertNotIn(row["target_event_id"], evidence["training_event_ids"])
        # e0 appears in both groups. Its held-out copy must not leak into
        # training, but independent events e1/e2 can still support transfer.
        e0_rows = [row for row in report["predictions"]
                   if row["target_event_id"] == "e0"]
        self.assertTrue(e0_rows)
        self.assertTrue(any(row["status"] == "HELD_OUT_MATCH" for row in e0_rows))
        for row in e0_rows:
            for evidence in row["component_evidence"].values():
                self.assertNotIn("e0", evidence["training_event_ids"])

    def test_conflicting_grounding_is_excluded(self):
        self.language.add_grounding(EventGrounding("g-conflict", "o0", "other",
                                                   "USER_CONFIRMED", "review-conflict"))
        report = self.learner.evaluate_leave_one_event_out({"trace_records": self.traces})
        self.assertEqual(report["rejected_observations"]["CONFLICTING_EVENT_GROUNDING"], 1)

    def test_unseen_components_abstain(self):
        changed = [dict(row, left={"surface": f"陌生左项{i}"},
                        right={"surface": f"陌生右项{i}"})
                   for i, row in enumerate(self.traces)]
        report = self.learner.evaluate_leave_one_event_out({"trace_records": changed})
        self.assertEqual(report["scored_prediction_count"], 0)
        self.assertTrue(all(row["status"] == "INSUFFICIENT_COMPONENT_EVIDENCE"
                            for row in report["predictions"]))


if __name__ == "__main__":
    unittest.main()
