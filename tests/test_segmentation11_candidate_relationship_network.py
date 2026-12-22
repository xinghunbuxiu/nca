import unittest

from experiments.segmentation11_candidate_relationship_network import build_candidate_relationship_network


def occurrence(oid, cid, surface, start, end, obs="obs-1", event=None, source=None, timestamp="t0", context="fixture"):
    return {
        "occurrence_id": oid, "candidate_id": cid, "surface": surface, "start": start, "end": end,
        "observation_id": obs, "event_id": event or f"event-{oid}",
        "source_node_id": source or f"source-{oid}", "timestamp": timestamp, "context": context,
    }


class CandidateRelationshipNetworkTests(unittest.TestCase):
    def test_overlap_containment_and_competition_are_retained(self):
        rows = [
            occurrence("outer", "c1", "青石桥", 0, 3),
            occurrence("inner", "c2", "青石", 0, 2),
            occurrence("cross", "c3", "石桥", 1, 3),
            occurrence("rival", "c4", "青石桥", 0, 3),
        ]
        result = build_candidate_relationship_network(rows)
        relations = {(e["source"], e["target"], e["relation"]) for e in result["edges"]}
        self.assertIn(("outer", "inner", "containment"), relations)
        self.assertIn(("outer", "cross", "partial_overlap"), relations)
        self.assertIn(("outer", "rival", "same_span_competition"), relations)
        self.assertEqual(len(result["occurrences"]), 4)
        self.assertEqual(result["selection"], "NONE_NO_WINNER_NO_SEGMENTATION_PATH")

    def test_adjacent_and_separated_cooccurrence_are_distinct(self):
        rows = [
            occurrence("a", "a", "云舟", 0, 2),
            occurrence("b", "b", "舟港", 2, 4),
            occurrence("c", "c", "青石", 6, 8),
        ]
        result = build_candidate_relationship_network(rows)
        relations = {e["relation"] for e in result["edges"]}
        self.assertIn("adjacency_composition", relations)
        self.assertIn("same_observation_cooccurrence", relations)

    def test_duplicate_surface_from_distinct_observations_is_not_deduplicated(self):
        rows = [
            occurrence("one", "motif", "云舟", 0, 2, obs="obs-A", event="evt-A", source="node-A", timestamp="t1", context="room-A"),
            occurrence("two", "motif", "云舟", 4, 6, obs="obs-B", event="evt-B", source="node-B", timestamp="t2", context="room-B"),
        ]
        result = build_candidate_relationship_network(rows)
        self.assertEqual(len(result["occurrences"]), 2)
        edge = next(e for e in result["edges"] if e["relation"] == "same_surface_distinct_observation")
        self.assertEqual(edge["provenance"]["source_event_id"], "evt-A")
        self.assertEqual(edge["provenance"]["target_event_id"], "evt-B")
        self.assertEqual(result["occurrences"][0]["context"], "room-A")
        self.assertEqual(result["occurrences"][1]["timestamp"], "t2")

    def test_cross_observation_shared_subsequence(self):
        rows = [
            occurrence("one", "a", "青石桥", 0, 3, obs="A"),
            occurrence("two", "b", "青石梁", 0, 3, obs="B"),
        ]
        result = build_candidate_relationship_network(rows)
        self.assertIn("cross_observation_shared_subsequence", {e["relation"] for e in result["edges"]})

    def test_provenance_required_and_occurrence_ids_unique(self):
        row = occurrence("x", "a", "云舟", 0, 2)
        with self.assertRaises(ValueError):
            build_candidate_relationship_network([{k:v for k,v in row.items() if k != "event_id"}])
        with self.assertRaises(ValueError):
            build_candidate_relationship_network([row, dict(row)])

    def test_components_include_isolated_occurrences(self):
        rows = [occurrence("a", "a", "云舟", 0, 2), occurrence("b", "b", "舟港", 1, 3), occurrence("isolated", "z", "青石桥", 0, 3, obs="other")]
        result = build_candidate_relationship_network(rows)
        self.assertEqual(sorted(map(len, result["connected_components"])), [1, 2])

    def test_invalid_spans_rejected(self):
        row = occurrence("x", "a", "云舟", 0, 3)
        with self.assertRaises(ValueError):
            build_candidate_relationship_network([row])


if __name__ == "__main__":
    unittest.main()
