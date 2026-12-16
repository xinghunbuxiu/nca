import unittest

from experiments.reference_binding_131 import ReferenceBindingLedger, ReferenceMention


class ReferenceBindingLedgerTests(unittest.TestCase):
    def setUp(self):
        self.ledger = ReferenceBindingLedger()

    def mention(self, mention_id="m1", surface="苹果", episode="e1"):
        return ReferenceMention(mention_id, surface, episode, ("input:1",))

    def test_single_candidate_is_only_a_hypothesis(self):
        result = self.ledger.record(self.mention(), ("concept-1",))
        self.assertEqual(result.status, "CANDIDATE")
        self.assertEqual(result.candidate_concept_ids, ("concept-1",))

    def test_multiple_candidates_remain_ambiguous(self):
        result = self.ledger.record(self.mention(), ("c2", "c1"))
        self.assertEqual(result.status, "AMBIGUOUS")
        self.assertEqual(result.candidate_concept_ids, ("c1", "c2"))

    def test_no_candidate_is_unknown_not_negative(self):
        result = self.ledger.record(self.mention(), ())
        self.assertEqual(result.status, "UNKNOWN")

    def test_same_surface_in_two_episodes_is_not_merged(self):
        first = self.ledger.record(self.mention("m1", "苹果", "e1"), ("c1",))
        second = self.ledger.record(self.mention("m2", "苹果", "e2"), ("c2",))
        self.assertNotEqual(first.mention_id, second.mention_id)
        self.assertEqual(len(self.ledger.mentions), 2)
        self.assertEqual(first.candidate_concept_ids, ("c1",))
        self.assertEqual(second.candidate_concept_ids, ("c2",))

    def test_reassessment_appends_and_does_not_overwrite_history(self):
        self.ledger.record(self.mention(), ("c1", "c2"))
        revised = self.ledger.reassess("m1", ("c2",), ("scene:later",))
        history = self.ledger.assessments_for("m1")
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0].status, "AMBIGUOUS")
        self.assertEqual(revised.status, "CANDIDATE")
        self.assertEqual(revised.revision, 2)
        self.assertIn("scene:later", revised.evidence_refs)

    def test_candidate_can_become_unknown_without_erasing_prior_candidate(self):
        self.ledger.record(self.mention(), ("c1",))
        self.ledger.reassess("m1", ())
        history = self.ledger.assessments_for("m1")
        self.assertEqual([x.status for x in history], ["CANDIDATE", "UNKNOWN"])

    def test_no_cross_mention_inference(self):
        self.ledger.record(self.mention("m1"), ("c1",))
        second = self.ledger.record(self.mention("m2", "苹果", "e2"), ())
        self.assertEqual(second.status, "UNKNOWN")

    def test_duplicate_mention_id_rejected(self):
        self.ledger.record(self.mention(), ("c1",))
        with self.assertRaises(ValueError):
            self.ledger.record(self.mention(), ("c1",))

    def test_invalid_evidence_reference_rejected(self):
        with self.assertRaises(ValueError):
            ReferenceMention("m", "苹果", "e", ())

    def test_unknown_mention_reassessment_rejected(self):
        with self.assertRaises(KeyError):
            self.ledger.reassess("missing", ("c1",))

    def test_invalid_candidate_ids_are_rejected_before_sorting(self):
        with self.assertRaises(ValueError):
            self.ledger.record(self.mention(), ("c1", 7))
        with self.assertRaises(ValueError):
            self.ledger.record(self.mention("m2"), ("",))


if __name__ == "__main__":
    unittest.main()
