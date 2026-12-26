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
            ("甲", "positive"), ("甲", "positive"),
            ("乙", "negative"), ("乙", "negative"),
        )):
            oid, eid = f"o{index}", f"e{index}"
            self.language.add_observation(LanguageObservation(oid, f"{surface}喜欢物", oid))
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
        self.assertEqual(item["candidates"][0]["distinct_event_count"], 2)
        self.assertEqual(item["interpretation"], "GROUNDED_LEXICAL_SUBSTITUTION_ASSOCIATION")

    def test_rejects_conflicting_event_grounding(self):
        self.language.add_grounding(EventGrounding(
            "conflict", "o0", "other-event", "USER_CONFIRMED", "second-source",
        ))
        report = self.learner.fit({"trace_records": self.traces})
        self.assertIn("o0", report["rejected_observation_ids"]["CONFLICTING_EVENT_GROUNDING"])
        center = next(x for x in report["comparisons"] if x["slot"] == "CENTER_CANDIDATE")
        candidate = next(x for x in center["candidates"] if x["candidate_surface"] == "甲")
        self.assertEqual(candidate["distinct_event_count"], 1)

    def test_insufficient_evidence_abstains(self):
        report = self.learner.fit({"trace_records": self.traces[:1]})
        item = next(x for x in report["comparisons"] if x["slot"] == "CENTER_CANDIDATE")
        self.assertEqual(item["status"], "ONLY_ONE_OBSERVED_SUBSTITUTION")


if __name__ == "__main__":
    unittest.main()
