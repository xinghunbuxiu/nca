import unittest

from experiments.segmentation11_inventory_coverage import audit_candidate_inventory_coverage


def occurrence(oid, candidate, surface, start, end):
    return {
        "occurrence_id": oid,
        "candidate_id": candidate,
        "surface": surface,
        "start": start,
        "end": end,
        "observation_id": "obs-fixed",
        "event_id": "event-" + oid,
        "source_node_id": "source-" + oid,
        "timestamp": "2026-12-01T09:00:00Z",
        "context": "fixed-authored-observation",
    }


class InventoryCoverageTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            occurrence("a", "cand-cloud", "云舟", 0, 2),
            occurrence("b", "cand-port", "舟港", 1, 3),
        ]

    def test_expansion_reveals_relation_without_changing_raw_observation(self):
        result = audit_candidate_inventory_coverage(self.rows, [
            {"view_id": "frozen", "inventory_version": "v1", "candidate_ids": ["cand-cloud"]},
            {"view_id": "expanded", "inventory_version": "v2", "candidate_ids": ["cand-cloud", "cand-port"]},
        ])
        comparison = result["view_comparisons"][0]
        self.assertEqual(comparison["state"], "INVENTORY_EXPANSION_REVEALS_RELATIONS")
        self.assertEqual(len(comparison["added_relation_signatures"]), 1)
        self.assertEqual(result["totals"]["raw_occurrence_count"], 2)
        self.assertEqual(result["inventory_views"][0]["excluded_occurrences"][0]["occurrence_id"], "b")

    def test_restriction_suppresses_relation_but_does_not_delete_raw_occurrence(self):
        result = audit_candidate_inventory_coverage(self.rows, [
            {"view_id": "expanded", "inventory_version": "v2", "candidate_ids": ["cand-cloud", "cand-port"]},
            {"view_id": "restricted", "inventory_version": "v3", "candidate_ids": ["cand-port"]},
        ])
        comparison = result["view_comparisons"][0]
        self.assertEqual(comparison["state"], "INVENTORY_RESTRICTION_SUPPRESSES_RELATIONS")
        self.assertEqual(len(comparison["removed_relation_signatures"]), 1)
        self.assertEqual(result["totals"]["raw_occurrence_count"], 2)
        self.assertEqual(result["inventory_views"][1]["excluded_occurrences"][0]["occurrence_id"], "a")

    def test_inventory_candidate_without_occurrence_is_not_negative_relation_evidence(self):
        result = audit_candidate_inventory_coverage(self.rows, [
            {"view_id": "v", "inventory_version": "v1", "candidate_ids": ["cand-cloud", "cand-port", "cand-stone"]},
        ])
        view = result["inventory_views"][0]
        self.assertEqual(view["inventory_candidate_ids_not_observed"], ["cand-stone"])
        self.assertEqual(view["eligible_candidate_ids_observed"], ["cand-cloud", "cand-port"])

    def test_adding_unobserved_inventory_member_does_not_change_topology(self):
        result = audit_candidate_inventory_coverage(self.rows, [
            {"view_id": "base", "inventory_version": "v1", "candidate_ids": ["cand-cloud", "cand-port"]},
            {"view_id": "plus", "inventory_version": "v2", "candidate_ids": ["cand-cloud", "cand-port", "cand-stone"]},
        ])
        self.assertEqual(result["view_comparisons"][0]["state"], "NO_RELATION_TOPOLOGY_CHANGE")
        self.assertEqual(result["view_comparisons"][0]["added_inventory_candidate_ids"], ["cand-stone"])

    def test_inventory_views_do_not_mutate_or_relabel_raw_rows(self):
        before = [dict(row) for row in self.rows]
        audit_candidate_inventory_coverage(self.rows, [
            {"view_id": "only-cloud", "inventory_version": "v1", "candidate_ids": ["cand-cloud"]},
        ])
        self.assertEqual(self.rows, before)

    def test_duplicate_inventory_candidate_rejected(self):
        with self.assertRaises(ValueError):
            audit_candidate_inventory_coverage(self.rows, [
                {"view_id": "v", "inventory_version": "v1", "candidate_ids": ["cand-cloud", "cand-cloud"]},
            ])

    def test_duplicate_view_id_rejected(self):
        view = {"view_id": "same", "inventory_version": "v1", "candidate_ids": ["cand-cloud"]}
        with self.assertRaises(ValueError):
            audit_candidate_inventory_coverage(self.rows, [view, dict(view, inventory_version="v2")])

    def test_multiple_observations_rejected(self):
        rows = [dict(self.rows[0]), dict(self.rows[1], observation_id="obs-other")]
        with self.assertRaises(ValueError):
            audit_candidate_inventory_coverage(rows, [
                {"view_id": "v", "inventory_version": "v1", "candidate_ids": ["cand-cloud", "cand-port"]},
            ])

    def test_empty_raw_observation_rejected(self):
        with self.assertRaises(ValueError):
            audit_candidate_inventory_coverage([], [])

    def test_no_winner_or_segmentation_path(self):
        result = audit_candidate_inventory_coverage(self.rows, [
            {"view_id": "v", "inventory_version": "v1", "candidate_ids": ["cand-cloud", "cand-port"]},
        ])
        self.assertEqual(result["policy"]["selection"], "NO_WINNER_NO_MERGE_NO_SEGMENTATION_PATH")


if __name__ == "__main__":
    unittest.main()
