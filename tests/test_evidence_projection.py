import unittest

from nca.evidence_lifecycle import EvidenceLifecycle
from nca.evidence_projection import EvidenceProjection
from nca.inference import InferenceEngine


class EvidenceProjectionTests(unittest.TestCase):
    def test_direct_proof_has_stable_evidence_id(self):
        lifecycle = EvidenceLifecycle()
        observed = lifecycle.observe("树属于植物。", "source-a")
        projection = EvidenceProjection(lifecycle)
        result = InferenceEngine(projection.memory).query("树", "IS_A", "植物")
        proofs = projection.annotate_proofs(result["proofs"])
        self.assertEqual(proofs[0]["facts"][0]["evidence_ids"], [observed["evidence_id"]])

    def test_identical_observations_keep_all_record_ids_after_memory_dedup(self):
        lifecycle = EvidenceLifecycle()
        first = lifecycle.observe("树属于植物。", "source-a")
        second = lifecycle.observe("树属于植物。", "source-a")
        projection = EvidenceProjection(lifecycle)
        self.assertEqual(len(projection.memory.facts), 1)
        result = InferenceEngine(projection.memory).query("树", "IS_A", "植物")
        proofs = projection.annotate_proofs(result["proofs"])
        self.assertEqual(proofs[0]["facts"][0]["evidence_ids"],
                         [first["evidence_id"], second["evidence_id"]])

    def test_distinct_sources_remain_distinct_proof_records(self):
        lifecycle = EvidenceLifecycle()
        first = lifecycle.observe("树属于植物。", "source-a")
        second = lifecycle.observe("树属于植物。", "source-b")
        projection = EvidenceProjection(lifecycle)
        result = InferenceEngine(projection.memory).query("树", "IS_A", "植物")
        proofs = projection.annotate_proofs(result["proofs"])
        ids = {p["facts"][0]["evidence_ids"][0] for p in proofs}
        self.assertEqual(ids, {first["evidence_id"], second["evidence_id"]})

    def test_retracted_record_is_absent_from_new_projection_and_proofs(self):
        lifecycle = EvidenceLifecycle()
        first = lifecycle.observe("树属于植物。", "source-a")
        second = lifecycle.observe("树属于植物。", "source-b")
        lifecycle.retract(first["evidence_id"], "source correction")
        projection = EvidenceProjection(lifecycle)
        result = InferenceEngine(projection.memory).query("树", "IS_A", "植物")
        proofs = projection.annotate_proofs(result["proofs"])
        ids = {item for proof in proofs for fact in proof["facts"]
               for item in fact["evidence_ids"]}
        self.assertEqual(ids, {second["evidence_id"]})

    def test_derived_proof_maps_every_fact_to_its_record_id(self):
        lifecycle = EvidenceLifecycle()
        first = lifecycle.observe("树属于植物。", "source-a")
        second = lifecycle.observe("植物属于生物。", "source-b")
        projection = EvidenceProjection(lifecycle)
        result = InferenceEngine(projection.memory).query("树", "IS_A", "生物")
        self.assertEqual(result["status"], "DERIVED")
        proofs = projection.annotate_proofs(result["proofs"])
        ids = {item for fact in proofs[0]["facts"] for item in fact["evidence_ids"]}
        self.assertEqual(ids, {first["evidence_id"], second["evidence_id"]})

    def test_annotation_rejects_fact_not_in_active_projection(self):
        lifecycle = EvidenceLifecycle()
        projection = EvidenceProjection(lifecycle)
        with self.assertRaises(ValueError):
            projection.annotate_proofs([{"facts": [{
                "subject": "树", "relation": "IS_A", "object": "植物",
                "polarity": True, "evidence": "树属于植物。", "source": "source-a"
            }]}])


if __name__ == "__main__":
    unittest.main()
