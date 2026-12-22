import unittest
from experiments.segmentation11_relationship_evolution import audit_relationship_evolution

def row(oid,cid,surface,obs,time,start,end):
    return {"occurrence_id":oid,"candidate_id":cid,"surface":surface,"observation_id":obs,
      "event_id":"E-"+oid,"source_node_id":"S-"+oid,"timestamp":time,"context":"fixture",
      "start":start,"end":end}

class RelationshipEvolutionTests(unittest.TestCase):
    def test_relation_persists_across_consecutive_observations(self):
        rows=[
          row("a1","A","云舟","o1","2026-12-01T00:00:00Z",0,2),
          row("b1","B","舟港","o1","2026-12-01T00:00:00Z",1,3),
          row("a2","A","云舟","o2","2026-12-02T00:00:00Z",0,2),
          row("b2","B","舟港","o2","2026-12-02T00:00:00Z",1,3)]
        result=audit_relationship_evolution(rows)
        partial=[x for x in result["relation_transitions"] if x["relation"]=="partial_overlap"]
        self.assertEqual([x["state"] for x in partial],["FIRST_OBSERVED","CONSECUTIVE_OBSERVATION"])
    def test_relation_reappears_after_gap_not_called_continuous(self):
        rows=[
          row("a1","A","云舟","o1","2026-12-01T00:00:00Z",0,2),row("b1","B","舟港","o1","2026-12-01T00:00:00Z",1,3),
          row("x","X","木桥","o2","2026-12-02T00:00:00Z",0,2),
          row("a3","A","云舟","o3","2026-12-03T00:00:00Z",0,2),row("b3","B","舟港","o3","2026-12-03T00:00:00Z",1,3)]
        result=audit_relationship_evolution(rows)
        partial=[x for x in result["relation_transitions"] if x["relation"]=="partial_overlap"]
        self.assertEqual([x["state"] for x in partial],["FIRST_OBSERVED","REOBSERVED_AFTER_GAP"])
        self.assertEqual(partial[-1]["gap_observation_count"],1)
    def test_absence_is_not_observation_of_disappearance(self):
        rows=[row("a","A","云舟","o1","2026-12-01T00:00:00Z",0,2),row("b","B","舟港","o1","2026-12-01T00:00:00Z",1,3),
              row("x","X","木桥","o2","2026-12-02T00:00:00Z",0,2)]
        result=audit_relationship_evolution(rows)
        self.assertIn("NOT_OBSERVED_IN_NEXT_SNAPSHOT",[x["state"] for x in result["relation_transitions"]])
    def test_exact_surface_variants_remain_distinct(self):
        rows=[row("a1","A","云舟","o1","2026-12-01T00:00:00Z",0,2),row("b1","B","舟港","o1","2026-12-01T00:00:00Z",1,3),
              row("a2","A","云舟港","o2","2026-12-02T00:00:00Z",0,3),row("b2","B","舟港","o2","2026-12-02T00:00:00Z",2,4)]
        result=audit_relationship_evolution(rows)
        self.assertEqual(result["totals"]["distinct_relation_signature_count"],2)
    def test_partial_overlap_preserves_spatial_endpoint_direction(self):
        rows=[
          row("a1","A","云舟","o1","2026-12-01T00:00:00Z",0,2),
          row("b1","B","舟港","o1","2026-12-01T00:00:00Z",1,3),
          row("a2","A","云舟","o2","2026-12-02T00:00:00Z",1,3),
          row("b2","B","舟港","o2","2026-12-02T00:00:00Z",0,2)]
        result=audit_relationship_evolution(rows)
        partial=[x for x in result["relation_transitions"] if x["relation"]=="partial_overlap"]
        self.assertEqual(len(partial),3)
        self.assertEqual(partial[1]["state"],"NOT_OBSERVED_IN_NEXT_SNAPSHOT")
        self.assertEqual(partial[2]["state"],"FIRST_OBSERVED")
    def test_snapshot_relation_retains_event_source_and_context_provenance(self):
        rows=[row("a","A","云舟","o1","2026-12-01T00:00:00Z",0,2),
              row("b","B","舟港","o1","2026-12-01T00:00:00Z",1,3)]
        rows[0]["event_id"]="event-A"; rows[0]["source_node_id"]="source-A"; rows[0]["context"]="home"
        rows[1]["event_id"]="event-B"; rows[1]["source_node_id"]="source-B"; rows[1]["context"]="work"
        result=audit_relationship_evolution(rows)
        evidence=result["snapshots"][0]["relation_signatures"][0]["occurrence_evidence"][0]
        self.assertEqual(evidence["provenance"]["source_event_id"],"event-A")
        self.assertEqual(evidence["provenance"]["target_node_id"],"source-B")
        self.assertEqual(evidence["source_context"],"home")
        self.assertEqual(evidence["target_context"],"work")
        self.assertEqual(len(result["occurrences"]),2)
    def test_observation_timestamp_must_be_consistent(self):
        rows=[row("a","A","云舟","o1","2026-12-01T00:00:00Z",0,2),row("b","B","舟港","o1","2026-12-02T00:00:00Z",1,3)]
        with self.assertRaises(ValueError): audit_relationship_evolution(rows)
    def test_distinct_observations_need_unique_timestamps(self):
        rows=[row("a","A","云舟","o1","2026-12-01T00:00:00Z",0,2),row("b","B","舟港","o2","2026-12-01T00:00:00Z",1,3)]
        with self.assertRaises(ValueError): audit_relationship_evolution(rows)
    def test_timezone_required(self):
        with self.assertRaises(ValueError):
            audit_relationship_evolution([row("a","A","云舟","o1","2026-12-01T00:00:00",0,2)])
    def test_empty_input(self):
        result=audit_relationship_evolution([])
        self.assertEqual(result["totals"]["observation_snapshot_count"],0)
        self.assertEqual(result["relation_transitions"],[])
    def test_input_order_invariant(self):
        rows=[row("a1","A","云舟","o1","2026-12-01T00:00:00Z",0,2),row("b1","B","舟港","o1","2026-12-01T00:00:00Z",1,3),
              row("a2","A","云舟","o2","2026-12-02T00:00:00Z",0,2),row("b2","B","舟港","o2","2026-12-02T00:00:00Z",1,3)]
        self.assertEqual(audit_relationship_evolution(rows),audit_relationship_evolution(list(reversed(rows))))

if __name__=="__main__": unittest.main()
