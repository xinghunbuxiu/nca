import unittest

from nca.hypotheses import Hypothesis, HypothesisEvidence, HypothesisRecord


class CompetingHypothesisRecordTests(unittest.TestCase):
    def hypotheses(self):
        return (
            Hypothesis("h-a", "q-1", "signal means state A", "context X predicts outcome A", "context X"),
            Hypothesis("h-b", "q-1", "signal means state B", "context X predicts outcome B", "context X"),
        )

    def test_competing_hypotheses_are_preserved_without_forcing_one_winner(self):
        record = HypothesisRecord(["obs-1", "obs-2"], self.hypotheses())
        self.assertEqual({item.hypothesis_id for item in record.hypotheses_for("q-1")}, {"h-a", "h-b"})
        self.assertTrue(all(item.status == "CANDIDATE" for item in record.hypotheses))

    def test_support_and_challenge_evidence_can_coexist(self):
        record = HypothesisRecord(["obs-1", "obs-2"], self.hypotheses())
        record.add_evidence(HypothesisEvidence("e-1", "h-a", "obs-1", "SUPPORTS", "matches prediction"))
        record.add_evidence(HypothesisEvidence("e-2", "h-a", "obs-2", "CHALLENGES", "counterexample"))
        record.add_evidence(HypothesisEvidence("e-3", "h-b", "obs-2", "LIMITS", "only applies in context Y"))
        self.assertEqual(
            {item.relation for item in record.evidence_for("h-a")},
            {"SUPPORTS", "CHALLENGES"},
        )
        self.assertEqual(record.evidence_for("h-b")[0].relation, "LIMITS")

    def test_exact_retries_are_idempotent_and_conflicts_rejected(self):
        record = HypothesisRecord(["obs-1"], self.hypotheses())
        item = HypothesisEvidence("e-1", "h-a", "obs-1", "SUPPORTS", "note")
        self.assertTrue(record.add_evidence(item))
        self.assertFalse(record.add_evidence(item))
        with self.assertRaisesRegex(ValueError, "already exists"):
            record.add_evidence(HypothesisEvidence("e-1", "h-a", "obs-1", "CHALLENGES", "changed"))

    def test_evidence_requires_existing_hypothesis_and_observation(self):
        record = HypothesisRecord(["obs-1"], self.hypotheses())
        with self.assertRaisesRegex(ValueError, "existing hypothesis"):
            record.add_evidence(HypothesisEvidence("e-1", "missing", "obs-1", "SUPPORTS", "note"))
        with self.assertRaisesRegex(ValueError, "observation reference"):
            record.add_evidence(HypothesisEvidence("e-2", "h-a", "missing", "SUPPORTS", "note"))

    def test_unknown_relation_is_rejected(self):
        record = HypothesisRecord(["obs-1"], self.hypotheses())
        with self.assertRaisesRegex(ValueError, "relation"):
            record.add_evidence(HypothesisEvidence("e-1", "h-a", "obs-1", "PROVES", "note"))

    def test_hypothesis_cannot_be_inserted_as_verified(self):
        record = HypothesisRecord()
        with self.assertRaisesRegex(ValueError, "remain CANDIDATE"):
            record.add_hypothesis(Hypothesis("h", "q", "claim", "prediction", "scope", "VERIFIED"))

    def test_snapshot_restore_round_trip(self):
        record = HypothesisRecord(["obs-1"], self.hypotheses())
        record.add_evidence(HypothesisEvidence("e-1", "h-a", "obs-1", "SUPPORTS", "note"))
        self.assertEqual(HypothesisRecord.restore(record.snapshot()).snapshot(), record.snapshot())

    def test_snapshot_rejects_unknown_fields(self):
        payload = HypothesisRecord(["obs-1"], self.hypotheses()).snapshot()
        payload["hypotheses"][0]["confidence"] = 0.99
        with self.assertRaisesRegex(ValueError, "invalid hypothesis record"):
            HypothesisRecord.restore(payload)


if __name__ == "__main__":
    unittest.main()
