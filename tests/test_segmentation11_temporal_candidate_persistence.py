import unittest
from experiments.segmentation11_temporal_candidate_persistence import audit_candidate_temporal_persistence

def item(oid,cid,surface,obs,event,source,time,context="ctx",parent=None):
    row={"occurrence_id":oid,"candidate_id":cid,"surface":surface,"observation_id":obs,"event_id":event,"source_node_id":source,"timestamp":time,"context":context}
    if parent: row["derived_from_event_id"]=parent
    return row

class TemporalPersistenceTests(unittest.TestCase):
    def test_recurrence_from_same_root_not_independent(self):
        r=audit_candidate_temporal_persistence([item("a","c","云舟","o1","E1","S1","2026-12-01T00:00:00Z"),item("b","c","云舟","o2","E2","S1","2026-12-02T00:00:00Z",parent="E1")])
        p=r["surface_profiles"][0]
        self.assertEqual(p["independent_root_event_ids"],["E1"])
        self.assertEqual(p["persistence_class"],"REPEATED_OBSERVATION_SAME_ROOT_LINEAGE")
        self.assertEqual(p["elapsed_seconds"],86400)
    def test_independent_roots_and_sources_visible(self):
        r=audit_candidate_temporal_persistence([item("a","c","云舟","o1","E1","S1","2026-12-01T00:00:00Z"),item("b","c","云舟","o2","E2","S2","2026-12-02T00:00:00Z")])
        p=r["surface_profiles"][0]
        self.assertEqual(p["independent_root_event_count"],2)
        self.assertEqual(p["independent_root_source_node_ids"],["S1","S2"])
    def test_copy_same_event_does_not_inflate_support(self):
        r=audit_candidate_temporal_persistence([item("a","c","云舟","o1","E1","S1","2026-12-01T00:00:00Z"),item("b","c","云舟","o2","E1","S1","2026-12-01T00:01:00Z")])
        p=r["surface_profiles"][0]
        self.assertEqual(p["occurrence_count"],2)
        self.assertEqual(p["unique_event_count"],1)
        self.assertEqual(p["independent_root_event_count"],1)
    def test_multi_parent_retains_both_roots(self):
        rows=[item("a","c","云舟","o1","E1","S1","2026-12-01T00:00:00Z"),item("b","c","云舟","o2","E2","S2","2026-12-02T00:00:00Z"),
        {"occurrence_id":"c","candidate_id":"c","surface":"云舟","observation_id":"o3","event_id":"E3","source_node_id":"S3","timestamp":"2026-12-03T00:00:00Z","context":"ctx","derived_from_event_ids":["E1","E2"]}]
        self.assertEqual(audit_candidate_temporal_persistence(rows)["surface_profiles"][0]["independent_root_event_ids"],["E1","E2"])
    def test_context_shift_is_provenance(self):
        r=audit_candidate_temporal_persistence([item("a","c","云舟","o1","E1","S1","2026-12-01T00:00:00Z","home"),item("b","c","云舟","o2","E2","S2","2026-12-02T00:00:00Z","work")])
        self.assertEqual(r["surface_profiles"][0]["context_values"],["home","work"])
    def test_surface_variants_not_merged(self):
        r=audit_candidate_temporal_persistence([item("a","c","青石桥","o1","E1","S1","2026-12-01T00:00:00Z"),item("b","c","青石梁","o2","E2","S2","2026-12-02T00:00:00Z")])
        self.assertEqual(r["totals"]["exact_surface_profile_count"],2)
        self.assertEqual(r["candidate_profiles"][0]["selection"],"NONE_COMPETING_SURFACES_RETAINED")
    def test_distinct_candidate_ids_not_merged(self):
        r=audit_candidate_temporal_persistence([item("a","c1","云舟","o1","E1","S1","2026-12-01T00:00:00Z"),item("b","c2","云舟","o2","E2","S2","2026-12-02T00:00:00Z")])
        self.assertEqual(r["totals"]["candidate_identity_count"],2)
        self.assertEqual(r["totals"]["exact_surface_profile_count"],2)
    def test_timezone_required(self):
        with self.assertRaises(ValueError): audit_candidate_temporal_persistence([item("a","c","云舟","o","E","S","2026-12-01T00:00:00")])
    def test_duplicate_occurrence_rejected(self):
        x=item("a","c","云舟","o","E","S","2026-12-01T00:00:00Z")
        with self.assertRaises(ValueError): audit_candidate_temporal_persistence([x,dict(x)])
    def test_empty_input(self):
        self.assertEqual(audit_candidate_temporal_persistence([])["surface_profiles"],[])

if __name__=="__main__": unittest.main()
