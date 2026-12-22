import unittest

from experiments.segmentation11_cross_context_overlap_profiles import (
    audit_cross_context_overlap_profiles,
)


def row(oid, cid, surface, start, end, obs, context):
    return {
        "occurrence_id": oid, "candidate_id": cid, "surface": surface,
        "start": start, "end": end, "observation_id": obs,
        "event_id": "evt-" + oid, "source_node_id": "node-" + oid,
        "timestamp": "2026-12-22T00:00:00Z", "context": context,
    }


class CrossContextOverlapProfileTests(unittest.TestCase):
    def test_same_overlap_geometry_repeats_across_contexts(self):
        rows = [
            row("a1", "A", "云舟", 0, 2, "chat-1", "chat"),
            row("b1", "B", "舟港", 1, 3, "chat-1", "chat"),
            row("a2", "A", "云舟", 2, 4, "doc-1", "document"),
            row("b2", "B", "舟港", 3, 5, "doc-1", "document"),
        ]
        result = audit_cross_context_overlap_profiles(rows)
        item = next(x for x in result["overlap_profiles"]
                    if x["relation"] == "partial_overlap")
        self.assertEqual(item["context_count"], 2)
        self.assertEqual(item["relative_start_offset"], 1)
        self.assertEqual(item["overlap_length"], 1)
        self.assertEqual(item["interpretation"],
                         "EXACT_OVERLAP_GEOMETRY_RECURS_IN_MULTIPLE_CONTEXTS")
        self.assertEqual(item["contexts"], [
            {"context": "chat", "occurrence_pair_count": 1, "distinct_observation_count": 1},
            {"context": "document", "occurrence_pair_count": 1, "distinct_observation_count": 1},
        ])

    def test_different_geometries_are_not_collapsed(self):
        rows = [
            row("a1", "A", "青石桥", 0, 3, "chat-1", "chat"),
            row("b1", "B", "石桥新", 1, 4, "chat-1", "chat"),
            row("a2", "A", "青石桥", 0, 3, "doc-1", "document"),
            row("b2", "B", "石桥新", 2, 5, "doc-1", "document"),
        ]
        result = audit_cross_context_overlap_profiles(rows)
        self.assertEqual(result["overlap_profile_count"], 2)
        pair = next(x for x in result["candidate_pair_profiles"]
                    if x["relation"] == "partial_overlap")
        self.assertEqual(pair["geometry_variant_count"], 2)
        self.assertEqual(pair["interpretation"],
                         "MULTIPLE_GEOMETRIES_RETAINED_NO_CANONICAL_ALIGNMENT")

    def test_single_context_overlap_is_not_cross_context_recurrence(self):
        rows = [
            row("a1", "A", "云舟", 0, 2, "chat-1", "chat"),
            row("b1", "B", "舟港", 1, 3, "chat-1", "chat"),
            row("c1", "C", "青石", 0, 2, "doc-1", "document"),
        ]
        result = audit_cross_context_overlap_profiles(rows)
        item = next(x for x in result["overlap_profiles"]
                    if x["relation"] == "partial_overlap")
        self.assertEqual(item["context_count"], 1)
        self.assertEqual(item["interpretation"],
                         "OVERLAP_GEOMETRY_OBSERVED_IN_ONE_CONTEXT_ONLY")

    def test_occurrences_and_provenance_are_preserved(self):
        rows = [
            row("a1", "A", "云舟", 0, 2, "chat-1", "chat"),
            row("b1", "B", "舟港", 1, 3, "chat-1", "chat"),
            row("a2", "A", "云舟", 0, 2, "chat-2", "chat"),
            row("b2", "B", "舟港", 1, 3, "chat-2", "chat"),
        ]
        result = audit_cross_context_overlap_profiles(rows)
        self.assertEqual(result["occurrence_count"], 4)
        self.assertEqual(len(result["occurrences"]), 4)
        edge = result["overlap_profiles"][0]["occurrence_pairs"][0]
        self.assertIn("provenance", edge)
        self.assertTrue(result["invariants"]["all_input_occurrences_preserved"])

    def test_one_observation_cannot_cross_contexts(self):
        rows = [
            row("a", "A", "云舟", 0, 2, "same", "chat"),
            row("b", "B", "舟港", 1, 3, "same", "document"),
        ]
        with self.assertRaises(ValueError):
            audit_cross_context_overlap_profiles(rows)

    def test_candidate_identity_cannot_change_surface(self):
        rows = [
            row("a", "A", "云舟", 0, 2, "obs-1", "chat"),
            row("b", "A", "舟港", 1, 3, "obs-1", "chat"),
        ]
        with self.assertRaises(ValueError):
            audit_cross_context_overlap_profiles(rows)

    def test_input_order_invariant(self):
        rows = [
            row("a1", "A", "云舟", 0, 2, "chat-1", "chat"),
            row("b1", "B", "舟港", 1, 3, "chat-1", "chat"),
            row("a2", "A", "云舟", 2, 4, "doc-1", "document"),
            row("b2", "B", "舟港", 3, 5, "doc-1", "document"),
        ]
        self.assertEqual(audit_cross_context_overlap_profiles(rows),
                         audit_cross_context_overlap_profiles(rows[::-1]))


if __name__ == "__main__":
    unittest.main()
