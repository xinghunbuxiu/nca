import unittest
from experiments.segmentation11_span_lineage_evidence_joint import audit_span_lineage_evidence


def row(oid, cid, event, source, start, end, parent=None):
    item = {
        "occurrence_id": oid, "candidate_id": cid,
        "observation_id": "obs-" + oid, "event_id": event,
        "source_node_id": source, "timestamp": "T-" + oid,
        "context": "controlled fixture context",
        "source_text_snapshot": "甲乙丙丁戊",
        "span": {"coordinate_system": "UNICODE_CODEPOINT", "start": start, "end": end},
    }
    if parent is not None:
        item["derived_from_event_id"] = parent
    return item


class SpanLineageEvidenceJointTests(unittest.TestCase):
    def test_joint_layers_do_not_inflate_roots_or_occurrences(self):
        rows = [
            row("o1", "A", "E1", "S1", 0, 3),
            row("o2", "B", "E1", "S1", 1, 4),
            row("o3", "C", "E2", "S2", 1, 4, "E1"),
            row("o4", "D", "E3", "S1", 0, 3),
            row("o5", "E", "E4", "S3", 0, 3, "MISSING-PARENT"),
        ]
        result = audit_span_lineage_evidence(rows, [
            {"transition_id": "t1", "kind": "REVISION",
             "from_candidate_ids": ["A"], "to_candidate_ids": ["A2"]}
        ])
        self.assertEqual(result["totals"]["occurrence_count"], 5)
        self.assertEqual(result["totals"]["overlap_pair_count"], 1)
        self.assertEqual(result["totals"]["independent_root_event_count"], 2)
        self.assertEqual(result["totals"]["unresolved_event_count"], 1)
        self.assertEqual(result["independent_evidence"]["candidate_support"]["A"]["independent_root_event_count"], 1)
        self.assertEqual(result["independent_evidence"]["candidate_support"]["B"]["independent_root_event_count"], 1)
        self.assertEqual(result["independent_evidence"]["candidate_support"]["C"]["independent_root_event_count"], 1)
        self.assertEqual(result["independent_evidence"]["candidate_support"]["D"]["independent_root_event_count"], 1)
        self.assertEqual(result["independent_evidence"]["candidate_support"]["E"]["independent_root_event_count"], 0)
        self.assertEqual(result["independent_evidence"]["candidate_support"]["C"]["independent_source_node_count"], 1)
        self.assertEqual(result["independent_evidence"]["candidate_support"]["C"]["derived_event_source_node_count"], 1)
        self.assertTrue(all(result["invariants"].values()))

    def test_one_occurrence_can_support_multiple_hypotheses_without_duplication(self):
        rows = [row("o1", "A", "E1", "S1", 0, 3)]
        transitions = [{
            "transition_id": "split-1", "kind": "SPLIT",
            "from_candidate_ids": ["A"], "to_candidate_ids": ["B", "C"],
        }]
        links = [
            {"link_id": "l1", "candidate_id": "B", "occurrence_id": "o1",
             "relation_type": "HYPOTHESIS_SUPPORT", "context": "fixture association"},
            {"link_id": "l2", "candidate_id": "C", "occurrence_id": "o1",
             "relation_type": "HYPOTHESIS_SUPPORT", "context": "fixture association"},
        ]
        result = audit_span_lineage_evidence(rows, transitions, links)
        self.assertEqual(result["totals"]["occurrence_count"], 1)
        self.assertEqual(result["totals"]["candidate_occurrence_link_count"], 3)
        self.assertEqual(result["totals"]["independent_root_event_count"], 1)
        for candidate_id in ("A", "B", "C"):
            self.assertEqual(result["hypothesis_support"][candidate_id]["occurrence_ids"], ["o1"])
            self.assertEqual(result["hypothesis_support"][candidate_id]["independent_root_event_count"], 1)
        self.assertEqual(len(result["independent_evidence"]["occurrences"]), 1)
        self.assertTrue(all(result["invariants"].values()))

    def test_duplicate_or_unknown_candidate_occurrence_links_rejected(self):
        rows = [row("o1", "A", "E1", "S1", 0, 3)]
        transitions = [{
            "transition_id": "split-1", "kind": "SPLIT",
            "from_candidate_ids": ["A"], "to_candidate_ids": ["B", "C"],
        }]
        duplicate = [{"link_id": "l1", "candidate_id": "A", "occurrence_id": "o1",
                      "relation_type": "HYPOTHESIS_SUPPORT"}]
        with self.assertRaises(ValueError):
            audit_span_lineage_evidence(rows, transitions, duplicate)
        unknown = [{"link_id": "l2", "candidate_id": "B", "occurrence_id": "missing",
                    "relation_type": "HYPOTHESIS_SUPPORT"}]
        with self.assertRaises(ValueError):
            audit_span_lineage_evidence(rows, transitions, unknown)

    def test_equal_spans_from_distinct_root_events_remain_distinct(self):
        rows = [row("a", "A", "E1", "S1", 0, 3),
                row("b", "B", "E2", "S2", 0, 3)]
        result = audit_span_lineage_evidence(rows)
        self.assertEqual(result["totals"]["overlap_pair_count"], 0)
        self.assertEqual(result["totals"]["independent_root_event_count"], 2)

    def test_same_root_multiple_sources_is_source_ambiguous_not_two_roots(self):
        rows = [row("a", "A", "E1", "S1", 0, 3),
                row("b", "B", "E1", "S2", 1, 4)]
        result = audit_span_lineage_evidence(rows)
        support = result["independent_evidence"]["candidate_support"]
        self.assertEqual(result["totals"]["independent_root_event_count"], 1)
        self.assertEqual(support["A"]["independent_root_event_count"], 1)
        self.assertEqual(support["B"]["independent_root_event_count"], 1)
        self.assertEqual(support["A"]["independent_source_node_count"], 0)
        self.assertEqual(support["A"]["independent_source_identity_ambiguous_root_event_ids"], ["E1"])

    def test_conflicting_parent_declarations_remain_unresolved(self):
        rows = [
            row("r", "R", "ROOT", "S1", 0, 2),
            row("c1", "C", "CHILD", "S2", 1, 3, "ROOT"),
            row("c2", "C", "CHILD", "S2", 1, 3, "OTHER"),
        ]
        result = audit_span_lineage_evidence(rows)
        self.assertEqual(result["independent_evidence"]["event_lineage"]["CHILD"]["status"],
                         "CONFLICTING_PARENT_DECLARATIONS")
        self.assertEqual(result["independent_evidence"]["event_lineage"]["CHILD"]["root_event_ids"], [])
        self.assertEqual(result["totals"]["independent_root_event_count"], 1)
        self.assertEqual(result["totals"]["unresolved_event_count"], 1)

    def test_multi_parent_merge_preserves_each_root_and_source(self):
        rows = [
            row("r1", "A", "R1", "S1", 0, 2),
            row("r2", "B", "R2", "S2", 1, 3),
            {**row("m", "M", "MERGED", "S3", 2, 4),
             "derived_from_event_ids": ["R1", "R2"]},
        ]
        result = audit_span_lineage_evidence(rows)
        lineage = result["independent_evidence"]["event_lineage"]["MERGED"]
        support = result["independent_evidence"]["candidate_support"]["M"]
        self.assertEqual(lineage["root_event_ids"], ["R1", "R2"])
        self.assertEqual(support["independent_root_event_count"], 2)
        self.assertEqual(support["independent_source_node_ids"], ["S1", "S2"])
        self.assertEqual(support["derived_event_source_node_ids"], ["S3"])
        self.assertEqual(result["totals"]["independent_root_event_count"], 2)

    def test_partial_parent_resolution_keeps_known_roots_and_unresolved_status(self):
        rows = [
            row("r", "R", "ROOT", "S1", 0, 2),
            {**row("c", "C", "CHILD", "S2", 1, 3),
             "derived_from_event_ids": ["ROOT", "MISSING"]},
        ]
        result = audit_span_lineage_evidence(rows)
        lineage = result["independent_evidence"]["event_lineage"]["CHILD"]
        self.assertEqual(lineage["root_event_ids"], ["ROOT"])
        self.assertEqual(lineage["status"], "PARTIALLY_UNRESOLVED_LINEAGE")
        self.assertEqual(result["totals"]["independent_root_event_count"], 1)
        self.assertEqual(result["totals"]["unresolved_event_count"], 1)

    def test_cycle_does_not_create_synthetic_root(self):
        rows = [
            {**row("a", "A", "E1", "S1", 0, 2), "derived_from_event_id": "E2"},
            {**row("b", "B", "E2", "S2", 1, 3), "derived_from_event_id": "E1"},
        ]
        result = audit_span_lineage_evidence(rows)
        self.assertEqual(result["totals"]["independent_root_event_count"], 0)
        self.assertEqual(result["totals"]["unresolved_event_count"], 2)
        self.assertEqual(result["totals"]["cyclic_event_count"], 2)

    def test_candidate_split_merge_never_duplicates_occurrences(self):
        rows = [row("a", "A", "E1", "S1", 0, 2),
                row("b", "B", "E2", "S2", 2, 4)]
        transitions = [
            {"transition_id": "split", "kind": "SPLIT",
             "from_candidate_ids": ["A"], "to_candidate_ids": ["A1", "A2"]},
            {"transition_id": "merge", "kind": "MERGE",
             "from_candidate_ids": ["A1", "A2"], "to_candidate_ids": ["M"]},
        ]
        result = audit_span_lineage_evidence(rows, transitions)
        trace = result["candidate_identity_lineage"]["occurrence_trace"]
        self.assertEqual(len(trace), 2)
        self.assertEqual(result["totals"]["occurrence_count"], 2)
        self.assertEqual(result["candidate_identity_lineage"]["totals"]["split_count"], 1)
        self.assertEqual(result["candidate_identity_lineage"]["totals"]["merge_count"], 1)
        self.assertEqual(result["totals"]["independent_root_event_count"], 2)


if __name__ == "__main__":
    unittest.main()
