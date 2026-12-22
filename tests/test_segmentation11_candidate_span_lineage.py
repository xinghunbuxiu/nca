import unittest
from experiments.segmentation11_candidate_span_lineage import audit_candidate_span_lineage

def occ(oid, cid, event, text="A😀猫B", start=1, end=3):
    return {"occurrence_id": oid, "candidate_id": cid, "event_id": event,
            "source_node_id": "src-"+event, "timestamp": "2026-12-01T00:00:00Z",
            "context": {"channel": "fixture"}, "source_text_snapshot": text,
            "span": {"coordinate_system": "UNICODE_CODEPOINT", "start": start, "end": end}}

class CandidateSpanLineageTests(unittest.TestCase):
    def test_revision_keeps_exact_original_span_and_context(self):
        x = audit_candidate_span_lineage([occ("o1","c1","e1")],
            [{"transition_id":"r","kind":"REVISION","from_candidate_ids":["c1"],"to_candidate_ids":["c2"]}])
        row=x["occurrence_trace"][0]
        self.assertEqual(row["surface"], "😀猫")
        self.assertEqual(row["span"], {"coordinate_system":"UNICODE_CODEPOINT","start":1,"end":3})
        self.assertEqual(row["context"], {"channel":"fixture"})
    def test_split_maps_subspans_without_copying_occurrence(self):
        x = audit_candidate_span_lineage([occ("o1","c1","e1")],
            [{"transition_id":"s","kind":"SPLIT","from_candidate_ids":["c1"],"to_candidate_ids":["c2","c3"]}],
            [{"occurrence_id":"o1","target_candidate_id":"c2","start":1,"end":2},
             {"occurrence_id":"o1","target_candidate_id":"c3","start":2,"end":3}])
        self.assertEqual(x["totals"]["occurrence_count"],1)
        self.assertEqual([m["surface"] for m in x["span_mappings"]],["😀","猫"])
    def test_merge_preserves_multiple_distinct_source_spans(self):
        x = audit_candidate_span_lineage([occ("o1","c1","e1"),occ("o2","c2","e2","猫😀石",0,2)],
            [{"transition_id":"m","kind":"MERGE","from_candidate_ids":["c1","c2"],"to_candidate_ids":["c3"]}])
        self.assertEqual([r["surface"] for r in x["occurrence_trace"]],["😀猫","猫😀"])
        self.assertEqual(x["totals"]["occurrence_count"],2)
    def test_rejects_byte_or_utf16_coordinate_claim(self):
        row=occ("o1","c1","e1");row["span"]["coordinate_system"]="UTF16_CODE_UNIT"
        with self.assertRaisesRegex(ValueError,"coordinate"): audit_candidate_span_lineage([row],[])
    def test_rejects_out_of_bounds_and_ambiguous_span(self):
        row=occ("o1","c1","e1");row["span"]["end"]=99
        with self.assertRaisesRegex(ValueError,"span"): audit_candidate_span_lineage([row],[])
        row=occ("o2","c2","e2");row["span"].pop("coordinate_system")
        with self.assertRaisesRegex(ValueError,"span"): audit_candidate_span_lineage([row],[])
    def test_rejects_mapping_outside_original_span_or_wrong_successor(self):
        tr=[{"transition_id":"s","kind":"SPLIT","from_candidate_ids":["c1"],"to_candidate_ids":["c2","c3"]}]
        with self.assertRaisesRegex(ValueError,"subspan"): audit_candidate_span_lineage([occ("o1","c1","e1")],tr,[{"occurrence_id":"o1","target_candidate_id":"c2","start":0,"end":3}])
        with self.assertRaisesRegex(ValueError,"successor"): audit_candidate_span_lineage([occ("o1","c1","e1")],tr,[{"occurrence_id":"o1","target_candidate_id":"c4","start":1,"end":2}])
    def test_rejects_missing_context_provenance(self):
        row=occ("o1","c1","e1");row["context"]=None
        with self.assertRaisesRegex(ValueError,"provenance"): audit_candidate_span_lineage([row],[])
if __name__=="__main__": unittest.main()
