import unittest

from experiments.segmentation11_hypothesis_identity import audit_hypothesis_identity
from experiments.segmentation11_hypothesis_competition import audit_hypothesis_competition


class HypothesisCompetitionTests(unittest.TestCase):
    def _audit(self, rows, assignments):
        identity = audit_hypothesis_identity(
            rows,
            [{"association_id": "A" + str(i), "candidate_id": cid,
              "hypothesis_id": hid, "occurrence_ids": [oid]}
             for i, (cid, hid, oid) in enumerate(assignments, 1)],
            [{"event_id": "R" + str(i), "association_id": "A" + str(i),
              "from_state": "PROPOSED", "to_state": "ACCEPTED",
              "expected_revision": 0, "reviewer_id": "reviewer",
              "occurred_at": "2026-12-23T10:00:0" + str(i) + "Z",
              "rationale": "explicit fixture decision", "evidence_refs": ["review-" + str(i)]}
             for i in range(1, len(assignments) + 1)],
        )
        return identity

    def test_equal_span_assigned_to_two_hypotheses_is_preserved_as_competition(self):
        rows = [
            {"occurrence_id": "o1", "candidate_id": "C1", "observation_id": "obs",
             "source_text_snapshot": "abcdef", "start": 0, "end": 3, "surface": "abc"},
            {"occurrence_id": "o2", "candidate_id": "C2", "observation_id": "obs",
             "source_text_snapshot": "abcdef", "start": 0, "end": 3, "surface": "abc"},
        ]
        identity = self._audit(rows, [("C1", "H1", "o1"), ("C2", "H2", "o2")])
        result = audit_hypothesis_competition(rows, identity)
        self.assertEqual(result["totals"]["competition_signal_count"], 1)
        self.assertEqual(result["competition_signals"][0]["relation"], "EQUAL")
        self.assertEqual(result["competition_signals"][0]["intersection_surface"], "abc")
        self.assertEqual(result["selection"], "NONE_NO_WINNER_NO_PREFERRED_HYPOTHESIS")

    def test_partial_overlap_is_reported_without_merging(self):
        rows = [
            {"occurrence_id": "o1", "candidate_id": "C1", "observation_id": "obs",
             "source_text_snapshot": "abcdef", "start": 0, "end": 3, "surface": "abc"},
            {"occurrence_id": "o2", "candidate_id": "C2", "observation_id": "obs",
             "source_text_snapshot": "abcdef", "start": 2, "end": 5, "surface": "cde"},
        ]
        identity = self._audit(rows, [("C1", "H1", "o1"), ("C2", "H2", "o2")])
        result = audit_hypothesis_competition(rows, identity)
        self.assertEqual(result["competition_signals"][0]["relation"], "PARTIAL_OVERLAP")
        self.assertEqual(result["competition_signals"][0]["intersection_span"], [2, 3])
        self.assertEqual(result["totals"]["assigned_occurrence_count"], 2)

    def test_unaccepted_assignments_do_not_create_competition(self):
        rows = [
            {"occurrence_id": "o1", "candidate_id": "C1", "observation_id": "obs",
             "source_text_snapshot": "abc", "start": 0, "end": 2, "surface": "ab"},
            {"occurrence_id": "o2", "candidate_id": "C2", "observation_id": "obs",
             "source_text_snapshot": "abc", "start": 0, "end": 2, "surface": "ab"},
        ]
        identity = audit_hypothesis_identity(rows, [
            {"association_id": "A1", "candidate_id": "C1", "hypothesis_id": "H1", "occurrence_ids": ["o1"]},
            {"association_id": "A2", "candidate_id": "C2", "hypothesis_id": "H2", "occurrence_ids": ["o2"]},
        ])
        result = audit_hypothesis_competition(rows, identity)
        self.assertEqual(result["competition_signals"], [])
        self.assertEqual(result["accepted_hypothesis_ids"], [])

    def test_disjoint_and_cross_observation_spans_do_not_compete(self):
        rows = [
            {"occurrence_id": "o1", "candidate_id": "C1", "observation_id": "obs1",
             "source_text_snapshot": "abcdef", "start": 0, "end": 2, "surface": "ab"},
            {"occurrence_id": "o2", "candidate_id": "C2", "observation_id": "obs1",
             "source_text_snapshot": "abcdef", "start": 3, "end": 5, "surface": "de"},
            {"occurrence_id": "o3", "candidate_id": "C3", "observation_id": "obs2",
             "source_text_snapshot": "abcdef", "start": 0, "end": 2, "surface": "ab"},
        ]
        identity = self._audit(rows, [("C1", "H1", "o1"), ("C2", "H2", "o2"), ("C3", "H3", "o3")])
        result = audit_hypothesis_competition(rows, identity)
        self.assertEqual(result["competition_signals"], [])

    def test_tampered_identity_projection_is_rejected(self):
        rows = [
            {"occurrence_id": "o1", "candidate_id": "C1", "observation_id": "obs",
             "source_text_snapshot": "abc", "start": 0, "end": 2, "surface": "ab"},
        ]
        identity = self._audit(rows, [("C1", "H1", "o1")])
        identity["semantic_hypothesis_projection"]["H1"]["occurrence_ids"] = []
        with self.assertRaisesRegex(ValueError, "does not match accepted association"):
            audit_hypothesis_competition(rows, identity)

    def test_occurrence_surface_must_match_exact_snapshot(self):
        rows = [
            {"occurrence_id": "o1", "candidate_id": "C1", "observation_id": "obs",
             "source_text_snapshot": "abc", "start": 0, "end": 2, "surface": "zz"},
        ]
        identity = self._audit(rows, [("C1", "H1", "o1")])
        with self.assertRaisesRegex(ValueError, "does not match"):
            audit_hypothesis_competition(rows, identity)


if __name__ == "__main__":
    unittest.main()
