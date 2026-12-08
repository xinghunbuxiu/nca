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

    def test_corrected_fact_uses_only_replacement_evidence_id(self):
        lifecycle = EvidenceLifecycle()
        old = lifecycle.observe("树属于动物。", "source-a")
        corrected = lifecycle.correct(old["evidence_id"], "树属于植物。", "source-a", "fact correction")
        projection = EvidenceProjection(lifecycle)
        engine = InferenceEngine(projection.memory)
        self.assertEqual(engine.query("树", "IS_A", "动物")["status"], "UNKNOWN")
        result = engine.query("树", "IS_A", "植物")
        proofs = projection.annotate_proofs(result["proofs"])
        self.assertEqual(proofs[0]["facts"][0]["evidence_ids"], [corrected["new_evidence_id"]])
        self.assertEqual(lifecycle.records[0].state, "SUPERSEDED")

    def test_snapshot_restore_preserves_active_proof_ids_after_correction(self):
        lifecycle = EvidenceLifecycle()
        old = lifecycle.observe("树属于动物。", "source-a")
        corrected = lifecycle.correct(old["evidence_id"], "树属于植物。", "source-a", "fact correction")
        restored = EvidenceLifecycle.restore(lifecycle.snapshot())
        self.assertEqual(restored.snapshot(), lifecycle.snapshot())
        projection = EvidenceProjection(restored)
        result = InferenceEngine(projection.memory).query("树", "IS_A", "植物")
        proofs = projection.annotate_proofs(result["proofs"])
        self.assertEqual(proofs[0]["facts"][0]["evidence_ids"], [corrected["new_evidence_id"]])

    def test_retracted_evidence_stays_absent_after_snapshot_restore(self):
        lifecycle = EvidenceLifecycle()
        old = lifecycle.observe("树属于植物。", "source-a")
        lifecycle.retract(old["evidence_id"], "withdrawn")
        restored = EvidenceLifecycle.restore(lifecycle.snapshot())
        projection = EvidenceProjection(restored)
        self.assertEqual(InferenceEngine(projection.memory).query("树", "IS_A", "植物")["status"], "UNKNOWN")

    def test_failed_correction_is_atomic_for_lifecycle_snapshot(self):
        lifecycle = EvidenceLifecycle()
        old = lifecycle.observe("树属于动物。", "source-a")
        before = lifecycle.snapshot()
        with self.assertRaises(ValueError):
            lifecycle.correct(old["evidence_id"], "树可能喜欢音乐。", "source-a", "unsupported")
        self.assertEqual(lifecycle.snapshot(), before)

    def test_stale_closed_fact_proof_is_rejected_after_correction(self):
        lifecycle = EvidenceLifecycle()
        old = lifecycle.observe("树属于动物。", "source-a")
        before_projection = EvidenceProjection(lifecycle)
        stale_result = InferenceEngine(before_projection.memory).query("树", "IS_A", "动物")
        lifecycle.correct(old["evidence_id"], "树属于植物。", "source-a", "fact correction")
        after_projection = EvidenceProjection(lifecycle)
        with self.assertRaises(ValueError):
            after_projection.annotate_proofs(stale_result["proofs"])


if __name__ == "__main__":
    unittest.main()
