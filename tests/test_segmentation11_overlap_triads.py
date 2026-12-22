import unittest

from experiments.segmentation11_overlap_triads import audit_overlap_triads


def row(oid, cid, surface, start, end, obs, context):
    return {
        "occurrence_id": oid, "candidate_id": cid, "surface": surface,
        "start": start, "end": end, "observation_id": obs,
        "event_id": "evt-" + oid, "source_node_id": "node-" + oid,
        "timestamp": "2026-12-22T00:00:00Z", "context": context,
    }


class OverlapTriadTests(unittest.TestCase):
    def test_chain_repeats_across_contexts(self):
        rows = [
            row("a1", "A", "云舟海", 0, 3, "chat-1", "chat"),
            row("b1", "B", "舟海港", 2, 5, "chat-1", "chat"),
            row("c1", "C", "海港湾", 4, 7, "chat-1", "chat"),
            row("a2", "A", "云舟海", 10, 13, "doc-1", "document"),
            row("b2", "B", "舟海港", 12, 15, "doc-1", "document"),
            row("c2", "C", "海港湾", 14, 17, "doc-1", "document"),
        ]
        result = audit_overlap_triads(rows)
        self.assertEqual(result["connected_triad_count"], 2)
        self.assertEqual(result["motif_profile_count"], 1)
        profile = result["motif_profiles"][0]
        self.assertEqual(profile["motif_type"], "CONNECTED_CHAIN")
        self.assertEqual(profile["context_count"], 2)
        self.assertEqual([edge["relation"] for edge in profile["edges"]],
                         ["partial_overlap", "partial_overlap"])

    def test_triangle_is_retained_as_distinct_topology(self):
        rows = [
            row("a", "A", "云舟海", 0, 3, "obs", "chat"),
            row("b", "B", "舟海港", 1, 4, "obs", "chat"),
            row("c", "C", "海港湾", 2, 5, "obs", "chat"),
        ]
        result = audit_overlap_triads(rows)
        self.assertEqual(result["connected_triad_count"], 1)
        self.assertEqual(result["triads"][0]["motif_type"], "TRIANGLE")
        self.assertEqual(len(result["triads"][0]["edges"]), 3)

    def test_disconnected_triple_is_not_a_motif(self):
        rows = [
            row("a", "A", "云舟海", 0, 3, "obs", "chat"),
            row("b", "B", "舟海港", 2, 5, "obs", "chat"),
            row("c", "C", "山川湖", 8, 11, "obs", "chat"),
        ]
        self.assertEqual(audit_overlap_triads(rows)["connected_triad_count"], 0)

    def test_candidate_identity_must_be_distinct(self):
        rows = [
            row("a", "A", "云舟海", 0, 3, "obs", "chat"),
            row("b", "B", "舟海港", 1, 4, "obs", "chat"),
            row("c", "A", "云舟海", 2, 5, "obs", "chat"),
        ]
        self.assertEqual(audit_overlap_triads(rows)["connected_triad_count"], 0)

    def test_all_branch_combinations_are_retained(self):
        rows = [
            row("a", "A", "云舟海", 0, 3, "obs", "chat"),
            row("b", "B", "舟海港", 1, 4, "obs", "chat"),
            row("c", "C", "海港湾", 2, 5, "obs", "chat"),
            row("d", "D", "海港城", 2, 5, "obs", "chat"),
        ]
        result = audit_overlap_triads(rows)
        self.assertGreaterEqual(result["connected_triad_count"], 2)
        self.assertEqual(
            sum(len(profile["occurrences"]) for profile in result["motif_profiles"]),
            result["connected_triad_count"],
        )
        self.assertTrue(result["invariants"]["no_triad_truncation"])

    def test_provenance_and_input_order_are_preserved(self):
        rows = [
            row("a", "A", "云舟海", 0, 3, "obs", "chat"),
            row("b", "B", "舟海港", 1, 4, "obs", "chat"),
            row("c", "C", "海港湾", 2, 5, "obs", "chat"),
        ]
        forward = audit_overlap_triads(rows)
        reverse = audit_overlap_triads(rows[::-1])
        self.assertEqual(forward, reverse)
        self.assertEqual(len(forward["triads"][0]["provenance"]), 3)
        self.assertEqual(len(forward["occurrences"]), 3)
        self.assertTrue(forward["invariants"]["all_input_occurrences_preserved"])

    def test_one_observation_cannot_cross_contexts(self):
        rows = [
            row("a", "A", "云舟海", 0, 3, "same", "chat"),
            row("b", "B", "舟海港", 1, 4, "same", "document"),
            row("c", "C", "海港湾", 2, 5, "same", "chat"),
        ]
        with self.assertRaises(ValueError):
            audit_overlap_triads(rows)

    def test_triads_do_not_cross_observation_boundaries(self):
        rows = [
            row("a", "A", "云舟海", 0, 3, "obs-1", "chat"),
            row("b", "B", "舟海港", 1, 4, "obs-1", "chat"),
            row("c", "C", "海港湾", 2, 5, "obs-2", "chat"),
        ]
        self.assertEqual(audit_overlap_triads(rows)["connected_triad_count"], 0)


if __name__ == "__main__":
    unittest.main()
