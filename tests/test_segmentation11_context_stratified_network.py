import unittest
from experiments.segmentation11_context_stratified_network import audit_context_stratified_network

def row(oid, cid, surface, start, end, obs, context, event=None):
    return {"occurrence_id":oid,"candidate_id":cid,"surface":surface,"start":start,"end":end,
        "observation_id":obs,"event_id":event or "evt-"+oid,"source_node_id":"node-"+oid,
        "timestamp":"2026-12-01T09:00:00Z","context":context}

class ContextStratifiedNetworkTests(unittest.TestCase):
    def test_cross_context_relation_is_pooled_only(self):
        result=audit_context_stratified_network([row("a","m","云舟",0,2,"oa","A","ea"),row("b","m","云舟",0,2,"ob","B","eb")])
        c=result["comparison"]
        self.assertEqual(result["pooled_network"]["edge_count"],1)
        self.assertEqual(c["within_context_union_signature_count"],0)
        self.assertEqual(c["cross_context_only_signature_count"],1)
        self.assertEqual(c["cross_context_only_relations"][0]["local_view_status"],"NOT_PRESENT_IN_ANY_SINGLE_CONTEXT_VIEW")
    def test_within_context_relation_in_both_views(self):
        result=audit_context_stratified_network([row("a","a","云舟",0,2,"oa","A"),row("b","b","舟港",1,3,"oa","A")])
        self.assertEqual(result["pooled_network"]["edge_count"],1)
        self.assertEqual(result["comparison"]["within_context_union_signature_count"],1)
        self.assertEqual(result["comparison"]["cross_context_only_signature_count"],0)
    def test_mixed_views_preserve_occurrences_and_provenance(self):
        rows=[row("a","a","云舟",0,2,"oa","A","ea"),row("b","b","舟港",1,3,"oa","A","ea"),row("c","a","云舟",0,2,"oc","B","ec")]
        result=audit_context_stratified_network(rows)
        self.assertEqual(len(result["occurrences"]),3)
        self.assertEqual(result["occurrences"][0]["event_id"],"ea")
        self.assertEqual(result["comparison"]["cross_context_only_signature_count"],1)
    def test_empty_context_rejected(self):
        with self.assertRaises(ValueError): audit_context_stratified_network([row("a","a","云舟",0,2,"oa","")])
    def test_input_order_invariant(self):
        rows=[row("a","a","云舟",0,2,"oa","A"),row("b","b","舟港",1,3,"oa","A"),row("c","a","云舟",0,2,"oc","B")]
        self.assertEqual(audit_context_stratified_network(rows)["comparison"],audit_context_stratified_network(rows[::-1])["comparison"])

if __name__=="__main__": unittest.main()
