import unittest

from experiments.run_segmentation11_raw_proposal_revision_chain import build_result


class RawProposalRevisionChainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = build_result()

    def test_all_end_to_end_invariants_hold(self):
        self.assertTrue(all(self.result["invariants"].values()))

    def test_only_explicit_resolution_activates_support(self):
        lifecycle = self.result["adjudication_lifecycle"]["lifecycle"]
        accepted = [x for x in lifecycle["links"] if x["lifecycle_state"] == "ACCEPTED"]
        self.assertEqual(len(accepted), 1)
        self.assertEqual(accepted[0]["revision"], 1)

    def test_unresolved_conflict_does_not_advance_revision(self):
        adjudication = self.result["adjudication_lifecycle"]["adjudication"]
        unresolved = [x for x in adjudication["conflicts"] if x["status"] == "UNRESOLVED"]
        lifecycle = self.result["adjudication_lifecycle"]["lifecycle"]
        for conflict in unresolved:
            row = next(x for x in lifecycle["links"] if x["link_id"] == conflict["link_id"])
            self.assertEqual(row["lifecycle_state"], "ACCEPTED")
            self.assertEqual(row["revision"], 1)
            self.assertFalse(any(e["link_id"] == row["link_id"]
                                 and e["expected_revision"] == conflict["expected_revision"]
                                 for e in self.result["adjudication_lifecycle"]["lifecycle_events"]))

    def test_training_evidence_is_provenance_only(self):
        rows = self.result["proposal_materialization"]["proposal_training_evidence"]
        self.assertTrue(all(x["role"] == "PROPOSAL_TRAINING_PROVENANCE_ONLY_NOT_ACCEPTED_SUPPORT"
                            for x in rows))

    def test_occurrence_source_offsets_are_exact(self):
        rows = self.result["proposal_materialization"]["occurrences"]
        self.assertTrue(all(x["source_text_snapshot"][x["start"]:x["end"]] == x["surface"]
                            for x in rows))


if __name__ == "__main__":
    unittest.main()
