import tempfile, unittest
from pathlib import Path
from nca.cognitive_cycle import CognitiveCycle

class CognitiveCycleTests(unittest.TestCase):
    def cycle(self):
        c=CognitiveCycle()
        r=c.observe("植物属于生物。植物需要水。树属于植物。动物属于生物。", "child-science-seed")
        self.assertEqual(r["new_fact_count"],4)
        return c
    def test_transitive_membership(self):
        r=self.cycle().ask("树属于生物吗？")
        self.assertEqual(r["status"],"DERIVED")
        self.assertEqual(r["proofs"][0]["rule"],"IS_A_TRANSITIVITY")
    def test_inherited_requirement(self):
        r=self.cycle().ask("树需要水吗？")
        self.assertEqual(r["status"],"DERIVED")
        self.assertEqual(r["proofs"][0]["rule"],"IS_A_INHERITS_REQUIRES")
    def test_unknown_is_not_guessed(self):
        r=self.cycle().ask("树需要土壤吗？")
        self.assertEqual(r["status"],"UNKNOWN")
        self.assertEqual(r["proofs"],[])
    def test_counter_evidence_surfaces_conflict(self):
        c=self.cycle(); c.observe("树不需要水。","counter-example")
        r=c.ask("树需要水吗？")
        self.assertEqual(r["status"],"CONFLICT")
        self.assertEqual({p["polarity"] for p in r["proofs"]},{True,False})
    def test_unsupported_input_not_learned(self):
        c=CognitiveCycle(); r=c.observe("树可能喜欢音乐。","unverified")
        self.assertEqual(r["parsed_count"],0); self.assertEqual(len(c.memory.facts),0)
    def test_duplicate_is_audited(self):
        c=CognitiveCycle(); c.observe("植物需要水。","book"); c.observe("植物需要水。","book")
        self.assertEqual(len(c.memory.facts),1); self.assertEqual(c.events[-1]["type"],"DUPLICATE_OBSERVATION")
    def test_snapshot_restore(self):
        c=self.cycle(); c.ask("树需要水吗？")
        d=CognitiveCycle.restore(c.snapshot())
        self.assertEqual(d.snapshot(),c.snapshot())
        self.assertEqual(d.ask("树属于生物吗？")["status"],"DERIVED")
    def test_save_load(self):
        c=self.cycle()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"state"/"cycle.json"; c.save(p); d=CognitiveCycle.load(p)
        self.assertEqual(c.snapshot(),d.snapshot())
    def test_schema_and_event_sequence_validation(self):
        with self.assertRaises(ValueError): CognitiveCycle.restore({"schema_version":9,"facts":[],"events":[]})
        with self.assertRaises(ValueError): CognitiveCycle.restore({"schema_version":1,"facts":[],"events":[{"sequence":2,"type":"X"}]})

if __name__=="__main__": unittest.main()
