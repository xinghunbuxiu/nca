import copy
import unittest

from nca.segmentation03_contrastive_inquiry import (
    ContrastiveInquiry,
    ContrastiveInquiryProtocol,
    ContrastiveResponse,
    ContrastiveSpan,
    SegmentationAlternative,
)
from nca.segmentation03_decision import OccurrenceDecisionEngine
from nca.segmentation03_hypotheses import CandidateHypothesisStore


OBSERVATIONS = {"opaque-region-01": "甲乙丙丁"}
REGION = (0, 4)


def make_protocol():
    store = CandidateHypothesisStore(OBSERVATIONS)
    store.add_occurrence("whole", "opaque-region-01", 0, 4, ["ev-whole"])
    store.add_occurrence("left", "opaque-region-01", 0, 2, ["ev-left"])
    store.add_occurrence("right", "opaque-region-01", 2, 4, ["ev-right"])
    return ContrastiveInquiryProtocol(store)


def make_inquiry(inquiry_id="contrast-q1"):
    return ContrastiveInquiry(
        inquiry_id=inquiry_id,
        observation_id="opaque-region-01",
        region_start=0,
        region_end=4,
        question="Which registered segmentation best explains this exact region?",
        alternatives=(
            SegmentationAlternative("one-unit", (
                ContrastiveSpan("whole", 0, 4, ("ev-whole",)),
            )),
            SegmentationAlternative("two-units", (
                ContrastiveSpan("left", 0, 2, ("ev-left",)),
                ContrastiveSpan("right", 2, 4, ("ev-right",)),
            )),
        ),
        uncertainty_reason="two incompatible registered segmentations remain",
    )


class Segmentation03ContrastiveInquiryTests(unittest.TestCase):
    def test_commits_grounded_competing_alternatives_and_selected_answer_updates_all_occurrences(self):
        protocol = make_protocol()
        committed = protocol.commit(make_inquiry())
        self.assertEqual(committed["sequence"], 1)
        self.assertEqual(len(committed["alternatives"]), 2)

        response = protocol.respond(ContrastiveResponse(
            "contrast-r1", "contrast-q1", "one-unit",
            "controlled-teacher", 1, "synthetic fixture answer",
        ))
        self.assertEqual(response["inquiry_digest"], committed["inquiry_digest"])
        store = protocol.journal().store()
        self.assertEqual(store.occurrence_status(
            "whole", "opaque-region-01", 0, 4)["status"], "SUPPORTED_HERE")
        self.assertEqual(store.occurrence_status(
            "left", "opaque-region-01", 0, 2)["status"], "REJECTED_HERE")
        self.assertEqual(store.occurrence_status(
            "right", "opaque-region-01", 2, 4)["status"], "REJECTED_HERE")
        decision = OccurrenceDecisionEngine(store).decide_region(
            "opaque-region-01", *REGION)
        self.assertEqual(decision["decision"], "SUPPORTED_LOCAL")

    def test_none_of_the_above_rejects_only_registered_local_candidates(self):
        protocol = make_protocol()
        protocol.commit(make_inquiry())
        protocol.respond(ContrastiveResponse(
            "contrast-r-none", "contrast-q1", "NONE_OF_THE_ABOVE",
            "controlled-teacher", 1,
        ))
        store = protocol.journal().store()
        self.assertEqual(
            [store.occurrence_status(x.candidate_id, x.observation_id, x.start, x.end)["status"]
             for x in store.occurrences()],
            ["REJECTED_HERE", "REJECTED_HERE", "REJECTED_HERE"],
        )
        self.assertFalse(store.candidate_status("whole")["status"] == "HAS_REJECTED_OCCURRENCE"
                         and store.candidate_status("whole")["occurrence_count"] > 1)

    def test_unsure_preserves_unknown_for_every_candidate_in_region(self):
        protocol = make_protocol()
        protocol.commit(make_inquiry())
        protocol.respond(ContrastiveResponse(
            "contrast-r-unsure", "contrast-q1", "UNSURE",
            "controlled-teacher", 1,
        ))
        store = protocol.journal().store()
        self.assertTrue(all(
            store.occurrence_status(x.candidate_id, x.observation_id, x.start, x.end)["status"] == "UNKNOWN"
            for x in store.occurrences()
        ))

    def test_contradictory_contrastive_answers_preserve_conflict(self):
        protocol = make_protocol()
        protocol.commit(make_inquiry())
        protocol.respond(ContrastiveResponse(
            "contrast-r1", "contrast-q1", "one-unit", "teacher", 1,
        ))
        protocol.respond(ContrastiveResponse(
            "contrast-r2", "contrast-q1", "two-units", "teacher", 2,
        ))
        store = protocol.journal().store()
        self.assertTrue(all(
            store.occurrence_status(x.candidate_id, x.observation_id, x.start, x.end)["status"] == "CONFLICT"
            for x in store.occurrences()
        ))

    def test_rejects_response_before_commit_unknown_option_and_duplicate_ids(self):
        protocol = make_protocol()
        with self.assertRaisesRegex(ValueError, "previously committed"):
            protocol.respond(ContrastiveResponse(
                "r0", "missing", "one-unit", "teacher", 1,
            ))
        protocol.commit(make_inquiry())
        with self.assertRaisesRegex(ValueError, "listed alternative"):
            protocol.respond(ContrastiveResponse(
                "r1", "contrast-q1", "not-listed", "teacher", 1,
            ))
        protocol.respond(ContrastiveResponse(
            "r1", "contrast-q1", "one-unit", "teacher", 1,
        ))
        with self.assertRaisesRegex(ValueError, "unique"):
            protocol.respond(ContrastiveResponse(
                "r1", "contrast-q1", "two-units", "teacher", 2,
            ))

    def test_rejects_missing_candidate_alternative_and_unregistered_spans(self):
        protocol = make_protocol()
        incomplete = make_inquiry()
        incomplete = ContrastiveInquiry(
            incomplete.inquiry_id, incomplete.observation_id, 0, 4,
            incomplete.question,
            (incomplete.alternatives[0],),
            incomplete.uncertainty_reason,
        )
        with self.assertRaisesRegex(ValueError, "at least two"):
            protocol.commit(incomplete)

        bad = make_inquiry()
        bad_alt = SegmentationAlternative("two-units", (
            ContrastiveSpan("left", 0, 2, ("ev-left",)),
            ContrastiveSpan("invented", 2, 4, ("fake-evidence",)),
        ))
        bad = ContrastiveInquiry(
            bad.inquiry_id, bad.observation_id, 0, 4, bad.question,
            (bad.alternatives[0], bad_alt), bad.uncertainty_reason,
        )
        with self.assertRaisesRegex(ValueError, "unregistered"):
            protocol.commit(bad)

    def test_rejects_unregistered_span_before_tiling(self):
        protocol = make_protocol()
        bad_alt = SegmentationAlternative("two-units", (
            ContrastiveSpan("left", 0, 2, ("ev-left",)),
            ContrastiveSpan("right", 3, 4, ("ev-right",)),
        ))
        bad = make_inquiry()
        bad = ContrastiveInquiry(
            bad.inquiry_id, bad.observation_id, 0, 4, bad.question,
            (bad.alternatives[0], bad_alt), bad.uncertainty_reason,
        )
        with self.assertRaisesRegex(ValueError, "unregistered"):
            protocol.commit(bad)

    def test_rejects_registered_candidate_omitted_from_all_alternatives(self):
        store = CandidateHypothesisStore(OBSERVATIONS)
        store.add_occurrence("whole", "opaque-region-01", 0, 4, ["ev-whole"])
        store.add_occurrence("left", "opaque-region-01", 0, 2, ["ev-left"])
        store.add_occurrence("right", "opaque-region-01", 2, 4, ["ev-right"])
        store.add_occurrence("crossing-fragment", "opaque-region-01", 1, 3, ["ev-cross"])
        protocol = ContrastiveInquiryProtocol(store)
        with self.assertRaisesRegex(ValueError, "do not account for every"):
            protocol.commit(make_inquiry())

    def test_rejects_evidence_from_another_occurrence(self):
        protocol = make_protocol()
        bad = make_inquiry()
        bad_alt = SegmentationAlternative("one-unit", (
            ContrastiveSpan("whole", 0, 4, ("ev-left",)),
        ))
        bad = ContrastiveInquiry(
            bad.inquiry_id, bad.observation_id, 0, 4, bad.question,
            (bad_alt, bad.alternatives[1]), bad.uncertainty_reason,
        )
        with self.assertRaisesRegex(ValueError, "exact occurrence"):
            protocol.commit(bad)

    def test_snapshot_restore_is_identical_and_tampering_fails(self):
        protocol = make_protocol()
        protocol.commit(make_inquiry())
        protocol.respond(ContrastiveResponse(
            "contrast-r1", "contrast-q1", "one-unit", "teacher", 1,
        ))
        snapshot = protocol.snapshot()
        restored = ContrastiveInquiryProtocol.restore(OBSERVATIONS, snapshot)
        self.assertEqual(restored.snapshot(), snapshot)

        tampered = copy.deepcopy(snapshot)
        tampered["inquiries"][0]["question"] = "changed"
        with self.assertRaisesRegex(ValueError, "digest"):
            ContrastiveInquiryProtocol.restore(OBSERVATIONS, tampered)

    def test_no_global_surface_promotion(self):
        observations = {
            "context-a": "甲乙丙丁",
            "context-b": "甲乙丙丁",
        }
        store = CandidateHypothesisStore(observations)
        store.add_occurrence("whole-a", "context-a", 0, 4, ["ev-a"])
        store.add_occurrence("left-a", "context-a", 0, 2, ["ev-la"])
        store.add_occurrence("right-a", "context-a", 2, 4, ["ev-ra"])
        store.add_occurrence("whole-b", "context-b", 0, 4, ["ev-b"])
        store.add_occurrence("left-b", "context-b", 0, 2, ["ev-lb"])
        store.add_occurrence("right-b", "context-b", 2, 4, ["ev-rb"])
        protocol = ContrastiveInquiryProtocol(store)
        q = make_inquiry()
        q = ContrastiveInquiry(
            "q-context-a", "context-a", 0, 4, q.question,
            (
                SegmentationAlternative("one-unit", (
                    ContrastiveSpan("whole-a", 0, 4, ("ev-a",)),
                )),
                SegmentationAlternative("two-units", (
                    ContrastiveSpan("left-a", 0, 2, ("ev-la",)),
                    ContrastiveSpan("right-a", 2, 4, ("ev-ra",)),
                )),
            ),
            q.uncertainty_reason,
        )
        protocol.commit(q)
        protocol.respond(ContrastiveResponse(
            "r-context-a", "q-context-a", "one-unit", "teacher", 1,
        ))
        other = protocol.journal().store()
        self.assertEqual(other.occurrence_status(
            "whole-b", "context-b", 0, 4)["status"], "UNREVIEWED")


if __name__ == "__main__":
    unittest.main()
