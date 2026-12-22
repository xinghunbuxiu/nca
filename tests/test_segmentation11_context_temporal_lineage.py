import unittest
from experiments.segmentation11_context_temporal_lineage import audit_context_temporal_lineage

def row(oid,cid,surface,start,end,obs,ts,ctx,event,source,parent=None):
    r={"occurrence_id":oid,"candidate_id":cid,"surface":surface,"start":start,"end":end,
       "observation_id":obs,"timestamp":ts,"context":ctx,"event_id":event,"source_node_id":source}
    if parent: r["derived_from_event_id"]=parent
    return r

class ContextTemporalLineageTests(unittest.TestCase):
    def test_joint_context_temporal_and_lineage_views(self):
        rows=[
          row("a1","cloud","云舟",0,2,"o1","2026-12-01T09:00:00Z","chat","e1","s1"),
          row("b1","port","舟港",1,3,"o1","2026-12-01T09:00:00Z","chat","e1","s1"),
          row("a2","cloud","云舟",0,2,"o2","2026-12-02T09:00:00Z","document","e1","s1"),
          row("b2","port","舟港",1,3,"o2","2026-12-02T09:00:00Z","document","e2","s2","e1"),
          row("a3","cloud","云舟",0,2,"o3","2026-12-03T09:00:00Z","meeting","e3","s3"),
          row("b3","port","舟港",1,3,"o3","2026-12-03T09:00:00Z","meeting","e3","s3")]
        result=audit_context_temporal_lineage(rows)
        self.assertEqual(len(result["independent_evidence"]["occurrences"]),6)
        self.assertEqual(result["independent_evidence"]["totals"]["unique_event_count"],3)
        self.assertEqual(result["independent_evidence"]["totals"]["independent_root_event_count"],2)
        self.assertEqual(len(result["observation_context_views"]),3)
        self.assertTrue(result["invariants"]["all_occurrences_preserved"])
        timeline=result["relation_context_timelines"][0]
        self.assertEqual([x["state"] for x in timeline["observations"]],["FIRST_CONTEXT_OBSERVATION","CONTEXT_SET_CHANGED","CONTEXT_SET_CHANGED"])
    def test_duplicate_event_from_another_source_is_not_new_root(self):
        rows=[row("a","c","云舟",0,2,"o1","2026-12-01T09:00:00Z","A","e1","s1"),
              row("b","c","云舟",0,2,"o2","2026-12-02T09:00:00Z","B","e1","s2")]
        result=audit_context_temporal_lineage(rows)
        self.assertEqual(result["independent_evidence"]["totals"]["independent_root_event_count"],1)
        self.assertEqual(result["independent_evidence"]["candidate_support"]["c"]["independent_root_event_count"],1)
        self.assertEqual(result["independent_evidence"]["candidate_support"]["c"]["independent_source_identity_ambiguous_root_event_ids"],["e1"])
    def test_derived_event_does_not_add_independent_root(self):
        rows=[row("a","c","云舟",0,2,"o1","2026-12-01T09:00:00Z","A","e1","s1"),
              row("b","c","云舟",0,2,"o2","2026-12-02T09:00:00Z","B","e2","s2","e1")]
        result=audit_context_temporal_lineage(rows)
        support=result["independent_evidence"]["candidate_support"]["c"]
        self.assertEqual(support["unique_event_count"],2)
        self.assertEqual(support["independent_root_event_count"],1)
    def test_empty_input_is_valid(self):
        result=audit_context_temporal_lineage([])
        self.assertEqual(result["independent_evidence"]["totals"]["occurrence_count"],0)

if __name__=="__main__": unittest.main()
