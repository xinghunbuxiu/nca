import unittest

from nca.event_experience import (
    EventConceptAdjudication, EventConceptLearner, EventExperienceArchive,
    EventFeatureEvidence, EventInstance,
)


class EventConceptLearnerTests(unittest.TestCase):
    def setUp(self):
        self.archive = EventExperienceArchive()
        for event_id in ("e1", "e2", "e3"):
            self.archive.add_event(EventInstance(event_id, f"sensor-{event_id}"))
            self.archive.adjudicate(EventConceptAdjudication(
                f"a-{event_id}", event_id, "impact-event", "USER_CONFIRMED",
                f"review-{event_id}",
            ))

    def feature(self, evidence_id, event_id, key, value):
        self.archive.add_feature(EventFeatureEvidence(
            evidence_id, event_id, key, value, "EXTERNAL_OBSERVATION",
            f"sensor-{event_id}",
        ))

    def test_separates_invariant_from_variable_features(self):
        for event_id, actor, object_id in (
            ("e1", "person-A", "cup-1"),
            ("e2", "person-B", "cup-2"),
            ("e3", "person-C", "cup-3"),
        ):
            self.feature(f"kind-{event_id}", event_id, "observed_outcome", "object_broken")
            self.feature(f"actor-{event_id}", event_id, "observed_actor", actor)
            self.feature(f"object-{event_id}", event_id, "observed_object", object_id)
        report = EventConceptLearner(self.archive).fit()
        features = {x["feature_key"]: x for x in report["concepts"][0]["features"]}
        self.assertEqual(features["observed_outcome"]["status"], "INVARIANT_CANDIDATE")
        self.assertEqual(features["observed_actor"]["status"], "VARIABLE_CANDIDATE")
        self.assertEqual(features["observed_object"]["status"], "VARIABLE_CANDIDATE")

    def test_missing_feature_is_not_filled_in(self):
        self.feature("out-1", "e1", "outcome", "broken")
        self.feature("out-2", "e2", "outcome", "broken")
        report = EventConceptLearner(self.archive).fit()
        feature = report["concepts"][0]["features"][0]
        self.assertEqual(feature["status"], "INCOMPLETE_COVERAGE")
        self.assertEqual(feature["missing_event_ids"], ["e3"])

    def test_conflicting_feature_evidence_is_preserved(self):
        self.feature("out-1", "e1", "outcome", "broken")
        self.feature("out-1b", "e1", "outcome", "intact")
        self.feature("out-2", "e2", "outcome", "broken")
        self.feature("out-3", "e3", "outcome", "broken")
        feature = EventConceptLearner(self.archive).fit()["concepts"][0]["features"][0]
        self.assertEqual(feature["status"], "CONFLICTING_EVIDENCE")
        self.assertEqual(feature["conflicts_by_event"]["e1"], ["broken", "intact"])
        self.assertEqual(len(feature["evidence"]), 4)

    def test_different_outcomes_are_not_averaged_into_one_invariant(self):
        self.feature("out-1", "e1", "outcome", "broken")
        self.feature("out-2", "e2", "outcome", "moved")
        self.feature("out-3", "e3", "outcome", "broken")
        feature = EventConceptLearner(self.archive).fit()["concepts"][0]["features"][0]
        self.assertEqual(feature["status"], "VARIABLE_CANDIDATE")
        self.assertEqual(feature["observed_values"], ["broken", "moved"])

    def test_conflicting_concept_labels_exclude_event_from_class_prototype(self):
        self.archive.adjudicate(EventConceptAdjudication(
            "a-e1-conflict", "e1", "other-concept", "USER_CONFIRMED", "review-extra",
        ))
        report = EventConceptLearner(self.archive).fit()
        self.assertEqual(report["concept_count"], 1)
        self.assertEqual(report["concepts"][0]["event_ids"], ["e2", "e3"])

    def test_held_out_instance_is_compared_without_auto_classification(self):
        self.feature("out-1", "e1", "outcome", "broken")
        self.feature("out-2", "e2", "outcome", "broken")
        self.feature("out-3", "e3", "outcome", "broken")
        self.archive.add_event(EventInstance("heldout", "new-sensor"))
        self.feature("out-h", "heldout", "outcome", "broken")
        result = EventConceptLearner(self.archive).analyze_instance(
            "heldout", "impact-event",
        )
        self.assertEqual(result["status"], "HELD_OUT_FEATURE_COMPARISON")
        self.assertEqual(result["comparisons"][0]["status"], "MATCHES_INVARIANT_CANDIDATE")
        self.assertEqual(result["class_assignment"], "NOT_PERFORMED")

    def test_model_inference_is_not_independent_evidence(self):
        with self.assertRaises(ValueError):
            self.archive.add_feature(EventFeatureEvidence(
                "bad", "e1", "outcome", "broken", "MODEL_INFERENCE", "model",
            ))

    def test_unadjudicated_events_do_not_create_a_concept(self):
        archive = EventExperienceArchive()
        archive.add_event(EventInstance("x", "source-x"))
        archive.add_feature(EventFeatureEvidence(
            "fx", "x", "outcome", "broken", "EXTERNAL_OBSERVATION", "sensor-x",
        ))
        self.assertEqual(EventConceptLearner(archive).fit()["concept_count"], 0)


if __name__ == "__main__":
    unittest.main()
