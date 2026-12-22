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
    def test_occurrence_provenance_is_preserved_without_inflating_root_count(self):
        first = r("o1", "root-A", "source-A")
        first.update({"timestamp": 1700000001, "context": "ctx-1", "char_start": 4, "char_end": 9})
        replay = r("o2", "root-A", "source-A")
        replay.update({"timestamp": 1700000002, "context": "ctx-2", "char_start": 12, "char_end": 17})
        result = self.run_rows([first, replay])
        self.assertEqual(result["occurrences"][0]["timestamp"], 1700000001)
        self.assertEqual(result["occurrences"][0]["context"], "ctx-1")
        self.assertEqual((result["occurrences"][0]["char_start"], result["occurrences"][0]["char_end"]), (4, 9))
        self.assertEqual(result["occurrences"][1]["timestamp"], 1700000002)
        self.assertEqual(result["occurrences"][1]["context"], "ctx-2")
        self.assertEqual(result["candidate_support"]["c"]["occurrence_count"], 2)
        self.assertEqual(result["candidate_support"]["c"]["independent_root_event_count"], 1)

    def test_missing_source_occurrence_marks_event_source_identity_partial(self):
        known = r("o1", "root-A", "source-A")
        missing = {"occurrence_id":"o2", "candidate_id":"c", "observation_id":"o2", "event_id":"root-A"}
        result = self.run_rows([known, missing])
        lineage = result["event_lineage"]["root-A"]
        support = result["candidate_support"]["c"]
        self.assertEqual(lineage["source_node_ids"], ["source-A"])
        self.assertEqual(lineage["source_identity_status"], "PARTIALLY_UNRESOLVED_SOURCE")
        self.assertEqual(lineage["missing_source_occurrence_ids"], ["o2"])
        self.assertEqual(support["independent_root_event_count"], 1)
        self.assertEqual(support["independent_source_node_count"], 0)
        self.assertEqual(support["observed_source_node_ids"], ["source-A"])

    def test_cycle_occurrence_provenance_is_kept_without_root_promotion(self):
        a = r("o1", "cycle-A", "source-A", ["cycle-B"])
        a.update({"timestamp": 10, "context": "cycle-context-A", "char_start": 1, "char_end": 3})
        b = r("o2", "cycle-B", "source-B", ["cycle-A"])
        b.update({"timestamp": 20, "context": "cycle-context-B", "char_start": 5, "char_end": 7})
        result = self.run_rows([a, b])
        support = result["candidate_support"]["c"]
        self.assertEqual(len(result["occurrences"]), 2)
        self.assertEqual(result["occurrences"][0]["context"], "cycle-context-A")
        self.assertEqual(result["occurrences"][1]["context"], "cycle-context-B")
        self.assertEqual(support["observed_source_node_ids"], ["source-A", "source-B"])
        self.assertEqual(support["independent_root_event_ids"], [])
        self.assertEqual(support["independent_source_node_ids"], [])


if __name__=="__main__": unittest.main()
