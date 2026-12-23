import unittest

from experiments.segmentation11_hypothesis_identity import (
    HypothesisIdentityError, audit_hypothesis_identity,
)


OCCURRENCES = [
    {"occurrence_id": "o1", "candidate_id": "surface-A", "observation_id": "ctx-1",
     "source_text_snapshot": "甲", "start": 0, "end": 1},
    {"occurrence_id": "o2", "candidate_id": "surface-A", "observation_id": "ctx-2",
     "source_text_snapshot": "乙", "start": 0, "end": 1},
    {"occurrence_id": "o3", "candidate_id": "surface-B", "observation_id": "ctx-3",
     "source_text_snapshot": "丙", "start": 0, "end": 1},
]


def event(eid, aid, before, after, revision, when="2026-12-23T10:00:00Z"):
    return {
        "event_id": eid, "association_id": aid, "from_state": before,
        "to_state": after, "expected_revision": revision,
        "reviewer_id": "reviewer-fixture", "occurred_at": when,
        "rationale": "explicit controlled-fixture adjudication",
        "evidence_refs": ["fixture-review-1"],
    }


class HypothesisIdentityTests(unittest.TestCase):
    def test_same_surface_occurrences_can_have_distinct_hypotheses(self):
        result = audit_hypothesis_identity(OCCURRENCES, [
            {"association_id": "a1", "candidate_id": "surface-A",
             "hypothesis_id": "hyp-X", "occurrence_ids": ["o1"]},
            {"association_id": "a2", "candidate_id": "surface-A",
             "hypothesis_id": "hyp-Y", "occurrence_ids": ["o2"]},
        ], [
            event("e1", "a1", "PROPOSED", "ACCEPTED", 0),
            event("e2", "a2", "PROPOSED", "ACCEPTED", 0, "2026-12-23T10:01:00Z"),
        ])
        self.assertEqual(result["semantic_hypothesis_projection"]["hyp-X"]["occurrence_ids"], ["o1"])
        self.assertEqual(result["semantic_hypothesis_projection"]["hyp-Y"]["occurrence_ids"], ["o2"])
        self.assertEqual(result["unassigned_occurrence_ids"], ["o3"])

    def test_different_surface_families_can_share_explicit_hypothesis(self):
        result = audit_hypothesis_identity(OCCURRENCES, [
            {"association_id": "a1", "candidate_id": "surface-A",
             "hypothesis_id": "hyp-shared", "occurrence_ids": ["o1"]},
            {"association_id": "a2", "candidate_id": "surface-B",
             "hypothesis_id": "hyp-shared", "occurrence_ids": ["o3"]},
        ], [
            event("e1", "a1", "PROPOSED", "ACCEPTED", 0),
            event("e2", "a2", "PROPOSED", "ACCEPTED", 0, "2026-12-23T10:01:00Z"),
        ])
        self.assertEqual(result["semantic_hypothesis_projection"]["hyp-shared"]["candidate_ids"],
                         ["surface-A", "surface-B"])
        self.assertEqual(result["semantic_hypothesis_projection"]["hyp-shared"]["occurrence_ids"],
                         ["o1", "o3"])

    def test_missing_hypothesis_identity_stays_unassigned(self):
        result = audit_hypothesis_identity(OCCURRENCES, [])
        self.assertEqual(result["semantic_hypothesis_projection"], {})
        self.assertEqual(result["unassigned_candidate_ids"], ["surface-A", "surface-B"])
        self.assertEqual(result["unassigned_occurrence_ids"], ["o1", "o2", "o3"])

    def test_proposed_or_retracted_assignment_never_enters_semantic_view(self):
        result = audit_hypothesis_identity(OCCURRENCES, [
            {"association_id": "a1", "candidate_id": "surface-A",
             "hypothesis_id": "hyp-X", "occurrence_ids": ["o1"]},
        ], [event("e1", "a1", "PROPOSED", "ACCEPTED", 0),
            event("e2", "a1", "ACCEPTED", "RETRACTED", 1, "2026-12-23T10:01:00Z")])
        self.assertEqual(result["semantic_hypothesis_projection"], {})
        self.assertEqual(result["associations"][0]["lifecycle_history"][0]["to_state"], "ACCEPTED")
        self.assertIn("o1", result["unassigned_occurrence_ids"])

    def test_identity_links_do_not_mutate_occurrence_provenance_or_count_evidence(self):
        before = [dict(row) for row in OCCURRENCES]
        result = audit_hypothesis_identity(OCCURRENCES, [
            {"association_id": "a1", "candidate_id": "surface-A",
             "hypothesis_id": "hyp-X", "occurrence_ids": ["o1"]},
        ], [event("e1", "a1", "PROPOSED", "ACCEPTED", 0)])
        self.assertEqual(OCCURRENCES, before)
        self.assertEqual(result["totals"]["independent_evidence_counted_by_this_module"], 0)
        self.assertEqual(result["totals"]["occurrence_count"], 3)

    def test_unknown_candidate_occurrence_and_implicit_hypothesis_rejected(self):
        with self.assertRaisesRegex(HypothesisIdentityError, "unknown candidate"):
            audit_hypothesis_identity(OCCURRENCES, [
                {"association_id": "a1", "candidate_id": "not-present",
                 "hypothesis_id": "hyp-X", "occurrence_ids": ["o1"]},
            ])
        with self.assertRaisesRegex(HypothesisIdentityError, "unknown occurrence"):
            audit_hypothesis_identity(OCCURRENCES, [
                {"association_id": "a1", "candidate_id": "surface-A",
                 "hypothesis_id": "hyp-X", "occurrence_ids": ["missing"]},
            ])
        with self.assertRaisesRegex(HypothesisIdentityError, "explicit and non-empty"):
            audit_hypothesis_identity(OCCURRENCES, [
                {"association_id": "a1", "candidate_id": "surface-A", "occurrence_ids": ["o1"]},
            ])

    def test_occurrence_must_belong_to_declared_candidate(self):
        with self.assertRaisesRegex(HypothesisIdentityError, "does not belong"):
            audit_hypothesis_identity(OCCURRENCES, [
                {"association_id": "a1", "candidate_id": "surface-A",
                 "hypothesis_id": "hyp-X", "occurrence_ids": ["o3"]},
            ])

    def test_stale_and_illegal_lifecycle_transitions_fail_closed(self):
        association = [{"association_id": "a1", "candidate_id": "surface-A",
                        "hypothesis_id": "hyp-X", "occurrence_ids": ["o1"]}]
        with self.assertRaisesRegex(HypothesisIdentityError, "stale"):
            audit_hypothesis_identity(OCCURRENCES, association, [
                event("e1", "a1", "PROPOSED", "ACCEPTED", 1)])
        with self.assertRaisesRegex(HypothesisIdentityError, "illegal"):
            audit_hypothesis_identity(OCCURRENCES, association, [
                event("e1", "a1", "PROPOSED", "RETRACTED", 0),
                event("e2", "a1", "RETRACTED", "ACCEPTED", 1,
                      "2026-12-23T10:01:00Z")])

    def test_duplicate_pair_and_timezone_naive_timestamp_rejected(self):
        row = {"association_id": "a1", "candidate_id": "surface-A",
               "hypothesis_id": "hyp-X", "occurrence_ids": ["o1"]}
        with self.assertRaisesRegex(HypothesisIdentityError, "duplicate candidate-hypothesis-occurrence"):
            audit_hypothesis_identity(OCCURRENCES, [row, {**row, "association_id": "a2"}])
        with self.assertRaisesRegex(HypothesisIdentityError, "timezone-aware"):
            audit_hypothesis_identity(OCCURRENCES, [row], [
                event("e1", "a1", "PROPOSED", "ACCEPTED", 0, "2026-12-23T10:00:00")])
        with self.assertRaisesRegex(HypothesisIdentityError, "event rows must be objects"):
            audit_hypothesis_identity(OCCURRENCES, [row], ["bad-event"])


if __name__ == "__main__":
    unittest.main()
