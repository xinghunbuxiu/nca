import unittest

from nca.event_experience import (
    EventConceptAdjudication, EventExperienceArchive, EventFeatureEvidence, EventInstance,
)
from nca.event_grounding import EventGrounding, EventGroundingArchive, LanguageObservation
from nca.lexical_substitution_learning import LexicalSubstitutionLearner


class LexicalSubstitutionLearnerTests(unittest.TestCase):
    def setUp(self):
        self.language = EventGroundingArchive()
        self.events = EventExperienceArchive()
        self.learner = LexicalSubstitutionLearner(self.language, self.events)
        self.traces = []
        for index, (surface, outcome) in enumerate((
            ("甲", "positive"), ("甲", "positive"), ("甲", "positive"),
            ("乙", "negative"), ("乙", "negative"), ("乙", "negative"),
        )):
            oid, eid = f"o{index}", f"e{index}"
            self.language.add_observation(LanguageObservation(oid, f"{surface}喜欢物", f"dialog-{index % 3}"))
            self.language.add_grounding(EventGrounding(
                f"g{index}", oid, eid, "EXTERNAL_OBSERVATION", f"source-{index}",
            ))
            self.events.add_event(EventInstance(eid, f"sensor-{index}"))
            self.events.adjudicate(EventConceptAdjudication(
                f"a{index}", eid, "preference-event", "USER_CONFIRMED", f"review-{index}",
            ))
            self.events.add_feature(EventFeatureEvidence(
                f"f{index}", eid, "outcome", outcome, "TASK_OUTCOME", f"task-{index}",
            ))
            self.traces.append({
                "observation_id": oid, "left": {"surface": "SUBJ"},
                "center": {"surface": surface}, "right": {"surface": "OBJ"},
                "left_gap": "", "right_gap": "",
            })

    def test_detects_feature_distribution_change_under_center_substitution(self):
        report = self.learner.fit({"trace_records": self.traces})
        item = next(x for x in report["comparisons"] if x["slot"] == "CENTER_CANDIDATE")
        self.assertEqual(item["status"], "SUBSTITUTION_DISTRIBUTION_DIFFERS")
        self.assertEqual(item["candidate_count"], 2)
        self.assertEqual(item["candidates"][0]["distinct_event_count"], 3)
        self.assertEqual(item["interpretation"], "GROUNDED_LEXICAL_SUBSTITUTION_ASSOCIATION")

    def test_rejects_conflicting_event_grounding(self):
        self.language.add_grounding(EventGrounding(
            "conflict", "o0", "other-event", "USER_CONFIRMED", "second-source",
        ))
        report = self.learner.fit({"trace_records": self.traces})
        self.assertIn("o0", report["rejected_observation_ids"]["CONFLICTING_EVENT_GROUNDING"])
        center = next(x for x in report["comparisons"] if x["slot"] == "CENTER_CANDIDATE")
        candidate = next(x for x in center["candidates"] if x["candidate_surface"] == "甲")
        self.assertEqual(candidate["distinct_event_count"], 2)

    def test_insufficient_evidence_abstains(self):
        report = self.learner.fit({"trace_records": self.traces[:1]})
        item = next(x for x in report["comparisons"] if x["slot"] == "CENTER_CANDIDATE")
        self.assertEqual(item["status"], "ONLY_ONE_OBSERVED_SUBSTITUTION")

    def test_leave_one_event_out_predicts_held_out_feature(self):
        report = self.learner.evaluate_leave_one_event_out({"trace_records": self.traces})
        self.assertGreaterEqual(report["scored_prediction_count"], 6)
        self.assertEqual(report["correct_count"], report["scored_prediction_count"])
        self.assertEqual(report["incorrect_count"], 0)
        self.assertEqual(report["accuracy"], 1.0)
        self.assertTrue(all(
            row["target_event_id"] not in row["training_event_ids"]
            for row in report["predictions"]
        ))

    def test_source_group_holdout_transfers_without_group_leakage(self):
        report = self.learner.evaluate_leave_one_source_group_out(
            {"trace_records": self.traces}
        )
        self.assertEqual(report["source_group_count"], 3)
        center_rows = [row for row in report["predictions"]
                       if row["slot"] == "CENTER_CANDIDATE"]
        self.assertEqual(len(center_rows), 6)
        self.assertEqual(
            sum(row["status"] == "HELD_OUT_MATCH" for row in center_rows), 6
        )
        for group in report["source_groups"]:
            self.assertTrue(
                set(group["held_out_event_ids"]).isdisjoint(group["training_event_ids"])
            )
        for row in report["predictions"]:
            self.assertNotIn(row["target_event_id"], row["training_event_ids"])

    def test_source_group_holdout_excludes_cross_group_event_duplicates(self):
        self.language.add_observation(LanguageObservation(
            "o-duplicate", "甲喜欢物", "dialog-1"
        ))
        self.language.add_grounding(EventGrounding(
            "g-duplicate", "o-duplicate", "e0", "EXTERNAL_OBSERVATION",
            "independent-duplicate",
        ))
        self.events.add_feature(EventFeatureEvidence(
            "f-duplicate", "e0", "outcome", "positive", "TASK_OUTCOME",
            "duplicate-task",
        ))
        self.traces.append({
            "observation_id": "o-duplicate", "left": {"surface": "SUBJ"},
            "center": {"surface": "甲"}, "right": {"surface": "OBJ"},
            "left_gap": "", "right_gap": "",
        })
        report = self.learner.evaluate_leave_one_source_group_out(
            {"trace_records": self.traces}
        )
        group = next(row for row in report["source_groups"]
                     if row["source_group_id"] == "dialog-1")
        self.assertIn("e0", group["held_out_event_ids"])
        self.assertNotIn("e0", group["training_event_ids"])
        duplicate_rows = [row for row in report["predictions"]
                          if row["observation_id"] == "o-duplicate"]
        for row in duplicate_rows:
            self.assertNotIn("e0", row["training_event_ids"])

    def test_leave_one_event_out_abstains_for_unseen_surface(self):
        traces = [
            dict(item, center={"surface": "新词"}) if item["observation_id"] == "o0" else item
            for item in self.traces
        ]
        report = self.learner.evaluate_leave_one_event_out({"trace_records": traces})
        center_rows = [row for row in report["predictions"]
                       if row["slot"] == "CENTER_CANDIDATE"
                       and row["target_event_id"] == "e0"]
        self.assertEqual(len(center_rows), 1)
        self.assertEqual(center_rows[0]["candidate_surface"], "新词")
        self.assertEqual(center_rows[0]["status"], "UNSEEN_CANDIDATE_OR_CONTEXT")


if __name__ == "__main__":
    unittest.main()
