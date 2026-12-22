import unittest
from experiments.segmentation11_candidate_span_overlap import audit_candidate_span_overlaps

def o(oid,cid,start,end,event="e1",source="s1",snapshot="甲乙丙丁戊"):
    return {"occurrence_id":oid,"candidate_id":cid,"event_id":event,"source_node_id":source,
            "source_text_snapshot":snapshot,"span":{"coordinate_system":"UNICODE_CODEPOINT","start":start,"end":end}}

class CandidateSpanOverlapTests(unittest.TestCase):
    def test_partial_overlap_is_reported_without_merging(self):
        r=audit_candidate_span_overlaps([o("o1","A",0,3),o("o2","B",2,5)])
        p=r["overlap_pairs"][0]
        self.assertEqual(p["relation"],"PARTIAL_OVERLAP")
        self.assertEqual(p["intersection_span"],[2,3])
        self.assertEqual(r["totals"]["occurrence_count"],2)
    def test_containment_and_equal_are_distinct(self):
        r=audit_candidate_span_overlaps([o("a","A",0,5),o("b","B",1,4),o("c","C",0,5)])
        self.assertEqual({x["relation"] for x in r["overlap_pairs"]},{"CONTAINS","EQUAL"})
    def test_adjacent_spans_are_disjoint(self):
        r=audit_candidate_span_overlaps([o("a","A",0,2),o("b","B",2,4)])
        self.assertEqual(r["overlap_pairs"],[])
    def test_different_event_or_source_not_compared(self):
        r=audit_candidate_span_overlaps([o("a","A",0,3),o("b","B",1,4,event="e2"),
                                         o("c","C",1,4,source="s2")])
        self.assertEqual(r["overlap_pairs"],[])
    def test_same_candidate_pair_not_cross_candidate_overlap(self):
        r=audit_candidate_span_overlaps([o("a","A",0,3),o("b","A",1,4)])
        self.assertEqual(r["overlap_pairs"],[])
    def test_overlap_does_not_inflate_event_or_occurrence_count(self):
        r=audit_candidate_span_overlaps([o("a","A",0,3),o("b","B",1,4),o("c","C",2,5)])
        self.assertEqual(r["totals"]["event_identity_count"],1)
        self.assertEqual(r["totals"]["overlap_pair_count"],3)
        self.assertTrue(r["invariants"]["overlap_pairs_do_not_claim_independent_evidence"])
    def test_rejects_ambiguous_or_invalid_coordinates(self):
        row=o("a","A",0,3);row["span"]["coordinate_system"]="UTF8_BYTE"
        with self.assertRaisesRegex(ValueError,"Unicode"): audit_candidate_span_overlaps([row])
        row=o("b","B",0,99)
        with self.assertRaisesRegex(ValueError,"span"): audit_candidate_span_overlaps([row])
    def test_input_order_invariance(self):
        rows=[o("a","A",0,3),o("b","B",1,4),o("c","C",2,5)]
        self.assertEqual(audit_candidate_span_overlaps(rows),audit_candidate_span_overlaps(list(reversed(rows))))
if __name__=="__main__": unittest.main()
