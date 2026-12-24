import unittest
from experiments.segmentation11_hypothesis_version_binding import HypothesisVersionBindingError, audit_hypothesis_version_bindings

IDENTITY = {"schema":"NCA-SEG11-HYPOTHESIS-IDENTITY-01","associations":[
 {"association_id":"a1","hypothesis_id":"h1","occurrence_ids":["o1"],"lifecycle_state":"ACCEPTED"},
 {"association_id":"a2","hypothesis_id":"h1","occurrence_ids":["o2"],"lifecycle_state":"PROPOSED"}]}
LINEAGE = {"schema":"NCA-SEG11-HYPOTHESIS-LINEAGE-01","versions":[
 {"hypothesis_version_id":"h1-v1","hypothesis_id":"h1"}, {"hypothesis_version_id":"h1-v2","hypothesis_id":"h1"},
 {"hypothesis_version_id":"h2-v1","hypothesis_id":"h2"}]}


class VersionBindingTests(unittest.TestCase):
    def test_exact_version_projection(self):
        r = audit_hypothesis_version_bindings(IDENTITY, LINEAGE, [
            {"binding_id":"b1","association_id":"a1","hypothesis_version_id":"h1-v1"}])
        self.assertEqual(r["version_occurrence_projection"], {"h1-v1":["o1"]})
        self.assertTrue(all(r["invariants"].values()))
        self.assertEqual(r["totals"]["independent_evidence_added"], 0)

    def test_accepted_assignment_requires_binding_and_no_revision_inheritance(self):
        with self.assertRaisesRegex(HypothesisVersionBindingError, "explicit version binding"):
            audit_hypothesis_version_bindings(IDENTITY, LINEAGE, [])
        with self.assertRaisesRegex(HypothesisVersionBindingError, "multiple versions"):
            audit_hypothesis_version_bindings(IDENTITY, LINEAGE, [
                {"binding_id":"b1","association_id":"a1","hypothesis_version_id":"h1-v1"},
                {"binding_id":"b2","association_id":"a1","hypothesis_version_id":"h1-v2"}])

    def test_wrong_version_and_nonaccepted_association_rejected(self):
        with self.assertRaisesRegex(HypothesisVersionBindingError, "does not match"):
            audit_hypothesis_version_bindings(IDENTITY, LINEAGE, [
                {"binding_id":"b1","association_id":"a1","hypothesis_version_id":"h2-v1"}])
        with self.assertRaisesRegex(HypothesisVersionBindingError, "currently or historically accepted"):
            audit_hypothesis_version_bindings(IDENTITY, LINEAGE, [
                {"binding_id":"b1","association_id":"a2","hypothesis_version_id":"h1-v1"}])


    def test_retracted_previously_accepted_assignment_keeps_exact_version_binding(self):
        identity = {"schema":"NCA-SEG11-HYPOTHESIS-IDENTITY-01","associations":[{
            "association_id":"a1","hypothesis_id":"h1","occurrence_ids":["o1"],
            "lifecycle_state":"RETRACTED","revision":2,
            "lifecycle_history":[
                {"event_id":"e1","to_state":"ACCEPTED"},
                {"event_id":"e2","to_state":"RETRACTED"}]}]}
        result = audit_hypothesis_version_bindings(identity, LINEAGE, [
            {"binding_id":"b1","association_id":"a1","hypothesis_version_id":"h1-v1"}])
        self.assertEqual(result["version_occurrence_projection"], {"h1-v1":["o1"]})
        self.assertEqual(result["totals"]["historically_accepted_association_count"], 1)
        self.assertTrue(all(result["invariants"].values()))

    def test_revision_chain_retraction_retains_historical_version_binding(self):
        identity = {"schema":"NCA-SEG11-HYPOTHESIS-IDENTITY-01","associations":[{
            "association_id":"a1","hypothesis_id":"h1","occurrence_ids":["o1"],
            "lifecycle_state":"RETRACTED","revision":2,"lifecycle_history":[]}],
            "review_ledger":{"resolutions":[
                {"resolution_id":"r1","selected_state":"ACCEPTED"},
                {"resolution_id":"r2","selected_state":"RETRACTED"}],
                "conflicts":[
                {"resolution_id":"r1","link_id":"a1","status":"RESOLVED"},
                {"resolution_id":"r2","link_id":"a1","status":"RESOLVED"}]}}
        result = audit_hypothesis_version_bindings(identity, LINEAGE, [
            {"binding_id":"b1","association_id":"a1","hypothesis_version_id":"h1-v1"}])
        self.assertEqual(result["version_occurrence_projection"], {"h1-v1":["o1"]})
        self.assertEqual(result["totals"]["historically_accepted_association_count"], 1)

    def test_unresolved_revision_chain_proposal_does_not_create_historical_binding(self):
        identity = {"schema":"NCA-SEG11-HYPOTHESIS-IDENTITY-01","associations":[{
            "association_id":"a1","hypothesis_id":"h1","occurrence_ids":["o1"],
            "lifecycle_state":"PROPOSED","revision":0,"lifecycle_history":[]}],
            "review_ledger":{"resolutions":[],"conflicts":[],"submissions":[
                {"link_id":"a1","proposed_state":"ACCEPTED","status":"CONFLICTING_SUBMISSION"}]}}
        with self.assertRaisesRegex(HypothesisVersionBindingError, "currently or historically accepted"):
            audit_hypothesis_version_bindings(identity, LINEAGE, [
                {"binding_id":"b1","association_id":"a1","hypothesis_version_id":"h1-v1"}])

    def test_unknown_version_rejected(self):
        with self.assertRaisesRegex(HypothesisVersionBindingError, "unknown hypothesis version"):
            audit_hypothesis_version_bindings(IDENTITY, LINEAGE, [
                {"binding_id":"b1","association_id":"a1","hypothesis_version_id":"missing"}])


if __name__ == "__main__":
    unittest.main()
