import unittest
from experiments.segmentation11_evidence_accounting import account_independent_evidence

def r(o,e,s,p=None):
    x={"occurrence_id":o,"candidate_id":"c","observation_id":o,"event_id":e,"source_node_id":s}
    if p is not None: x["derived_from_event_ids"]=p
    return x

class AdversarialLineageTests(unittest.TestCase):
    def run_rows(self, rows): return account_independent_evidence(rows)
    def test_known_root_plus_missing_parent_is_partial(self):
        x=self.run_rows([r("1","A","sa"),r("2","B","sb",["A","missing"])])
        self.assertEqual(x["event_lineage"]["B"]["root_event_ids"],["A"])
        self.assertEqual(x["event_lineage"]["B"]["status"],"PARTIALLY_UNRESOLVED_LINEAGE")
        self.assertEqual(x["candidate_support"]["c"]["independent_source_node_ids"],["sa"])
    def test_conflict_status_propagates_to_descendant(self):
        x=self.run_rows([r("1","A","sa"),r("2","B","sb"),r("3","C","sc",["A"]),r("4","C","sc",["B"]),r("5","D","sd",["C"])])
        self.assertEqual(x["event_lineage"]["C"]["status"],"CONFLICTING_PARENT_DECLARATIONS")
        self.assertEqual(x["event_lineage"]["D"]["status"],"PARTIALLY_UNRESOLVED_LINEAGE")
        self.assertEqual(x["event_lineage"]["D"]["root_event_ids"],[])
        self.assertNotIn("D",x["candidate_support"]["c"]["independent_root_event_ids"])
    def test_root_merged_with_cycle_keeps_only_known_root(self):
        x=self.run_rows([r("1","A","sa"),r("2","B","sb",["C"]),r("3","C","sc",["B"]),r("4","D","sd",["A","B"])])
        self.assertEqual(x["event_lineage"]["D"]["root_event_ids"],["A"])
        self.assertEqual(x["event_lineage"]["D"]["status"],"PARTIALLY_UNRESOLVED_LINEAGE")
        self.assertEqual(x["candidate_support"]["c"]["independent_source_node_ids"],["sa"])
        self.assertEqual(x["totals"]["cyclic_event_count"],2)
    def test_disjoint_cycles_do_not_contaminate_valid_root(self):
        x=self.run_rows([r("1","A","sa",["B"]),r("2","B","sb",["A"]),r("3","C","sc",["D"]),r("4","D","sd",["C"]),r("5","E","se")])
        self.assertEqual(x["totals"]["cyclic_event_count"],4)
        self.assertEqual(x["totals"]["independent_root_event_count"],1)
        self.assertEqual(x["event_lineage"]["E"]["status"],"ROOT_EVENT")
    def test_conflict_and_missing_branch_are_not_promoted(self):
        x=self.run_rows([r("1","A","sa"),r("2","B","sb"),r("3","C","sc",["A"]),r("4","C","sc",["B"]),r("5","D","sd",["C","missing"])])
        self.assertEqual(x["event_lineage"]["D"]["status"],"PARTIALLY_UNRESOLVED_LINEAGE")
        self.assertEqual(x["event_lineage"]["D"]["root_event_ids"],[])
        self.assertEqual(x["totals"]["independent_root_event_count"],2)

if __name__=="__main__": unittest.main()
