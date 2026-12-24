import unittest
from nca.cognitive_cycle import CognitiveCycle


class HeldoutCompositionProvenanceTests(unittest.TestCase):
    def heldout_cycle(self):
        cycle = CognitiveCycle()
        result = cycle.observe(
            "蕨类属于苔藓。苔藓属于植物。植物属于生物。植物需要水。",
            "heldout-botany-source",
        )
        self.assertEqual(result["new_fact_count"], 4)
        return cycle

    def test_two_hop_membership_composes_on_unseen_entities(self):
        result = self.heldout_cycle().ask("蕨类属于生物吗？")
        self.assertEqual(result["status"], "DERIVED")
        self.assertEqual(result["proofs"][0]["rule"], "IS_A_TRANSITIVITY")
        self.assertEqual([f["subject"] for f in result["proofs"][0]["facts"]],
                         ["蕨类", "苔藓", "植物"])

    def test_requirement_inheritance_composes_over_two_hop_membership(self):
        result = self.heldout_cycle().ask("蕨类需要水吗？")
        self.assertEqual(result["status"], "DERIVED")
        proof = result["proofs"][0]
        self.assertEqual(proof["rule"], "IS_A_INHERITS_REQUIRES")
        self.assertEqual([(f["subject"], f["relation"], f["object"]) for f in proof["facts"]],
                         [("蕨类", "IS_A", "苔藓"), ("苔藓", "IS_A", "植物"),
                          ("植物", "REQUIRES", "水")])

    def test_source_and_evidence_survive_into_derived_proof(self):
        result = self.heldout_cycle().ask("蕨类需要水吗？")
        facts = result["proofs"][0]["facts"]
        self.assertEqual({f["source"] for f in facts}, {"heldout-botany-source"})
        self.assertEqual({f["evidence"] for f in facts},
                         {"蕨类属于苔藓。", "苔藓属于植物。", "植物需要水。"})

    def test_distinct_sources_are_not_collapsed(self):
        cycle = CognitiveCycle()
        cycle.observe("植物需要水。", "source-A")
        cycle.observe("植物需要水。", "source-B")
        result = cycle.ask("植物需要水吗？")
        self.assertEqual(result["status"], "DIRECT")
        self.assertEqual({p["facts"][0]["source"] for p in result["proofs"]},
                         {"source-A", "source-B"})
        self.assertEqual(len(cycle.memory.facts), 2)

    def test_provenance_survives_snapshot_restore(self):
        cycle = self.heldout_cycle()
        restored = CognitiveCycle.restore(cycle.snapshot())
        result = restored.ask("蕨类需要水吗？")
        self.assertEqual(result["status"], "DERIVED")
        self.assertEqual({f["source"] for f in result["proofs"][0]["facts"]},
                         {"heldout-botany-source"})

    def test_missing_link_remains_unknown(self):
        result = self.heldout_cycle().ask("蕨类属于动物吗？")
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(result["proofs"], [])


if __name__ == "__main__":
    unittest.main()
