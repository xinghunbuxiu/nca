import unittest

from experiments.segmentation11_hypothesis_lineage import audit_hypothesis_lineage


def version(vid, hid, number, created):
    return {"hypothesis_version_id": vid, "hypothesis_id": hid,
            "version": number, "created_at": created}


class HypothesisLineageTests(unittest.TestCase):
    def test_revision_preserves_identity_and_history(self):
        rows = [version("v1", "h1", 1, "2026-12-01T00:00:00Z"),
                version("v2", "h1", 2, "2026-12-02T00:00:00Z")]
        result = audit_hypothesis_lineage(rows, [{
            "transition_id": "rev1", "kind": "REVISION",
            "from_version_ids": ["v1"], "to_version_ids": ["v2"],
            "timestamp": "2026-12-02T00:00:00Z", "rationale": "controlled revision"}])
        self.assertEqual(result["versions"][0]["descendant_version_ids"], ["v2"])
        self.assertEqual(result["totals"]["active_leaf_version_count"], 1)
        self.assertTrue(all(result["invariants"].values()))

    def test_split_preserves_one_parent_and_creates_distinct_hypotheses(self):
        rows = [version("v1", "h1", 1, "2026-12-01T00:00:00Z"),
                version("v2", "h2", 1, "2026-12-02T00:00:00Z"),
                version("v3", "h3", 1, "2026-12-02T00:00:00Z")]
        result = audit_hypothesis_lineage(rows, [{
            "transition_id": "split1", "kind": "SPLIT",
            "from_version_ids": ["v1"], "to_version_ids": ["v2", "v3"],
            "timestamp": "2026-12-02T00:00:00Z"}])
        self.assertEqual(result["versions"][0]["descendant_version_ids"], ["v2", "v3"])
        self.assertEqual(result["totals"]["independent_evidence_added"], 0)
        self.assertEqual(result["totals"]["occurrences_created_or_duplicated"], 0)

    def test_merge_retains_both_parent_histories(self):
        rows = [version("v1", "h1", 1, "2026-12-01T00:00:00Z"),
                version("v2", "h2", 1, "2026-12-01T00:00:00Z"),
                version("v3", "h3", 1, "2026-12-02T00:00:00Z")]
        result = audit_hypothesis_lineage(rows, [{
            "transition_id": "merge1", "kind": "MERGE",
            "from_version_ids": ["v1", "v2"], "to_version_ids": ["v3"],
            "timestamp": "2026-12-02T00:00:00Z"}])
        target = next(x for x in result["versions"] if x["hypothesis_version_id"] == "v3")
        self.assertEqual(target["parent_version_ids"], ["v1", "v2"])
        self.assertEqual(result["totals"]["merge_count"], 1)

    def test_transition_cannot_predate_target_version(self):
        rows = [version("v1", "h1", 1, "2026-12-01T00:00:00Z"),
                version("v2", "h1", 2, "2026-12-03T00:00:00Z")]
        with self.assertRaisesRegex(ValueError, "target version cannot predate"):
            audit_hypothesis_lineage(rows, [{
                "transition_id": "rev1", "kind": "REVISION",
                "from_version_ids": ["v1"], "to_version_ids": ["v2"],
                "timestamp": "2026-12-04T00:00:00Z"}])

    def test_revision_cannot_change_identity_or_skip_version(self):
        rows = [version("v1", "h1", 1, "2026-12-01T00:00:00Z"),
                version("v2", "h2", 2, "2026-12-02T00:00:00Z")]
        with self.assertRaisesRegex(ValueError, "preserve hypothesis_id"):
            audit_hypothesis_lineage(rows, [{
                "transition_id": "bad", "kind": "REVISION",
                "from_version_ids": ["v1"], "to_version_ids": ["v2"],
                "timestamp": "2026-12-02T00:00:00Z"}])

    def test_version_numbers_must_be_unique_and_contiguous(self):
        rows = [version("v1", "h1", 1, "2026-12-01T00:00:00Z"),
                version("v3", "h1", 3, "2026-12-03T00:00:00Z")]
        with self.assertRaisesRegex(ValueError, "contiguous"):
            audit_hypothesis_lineage(rows, [])
        duplicate = [version("v1", "h1", 1, "2026-12-01T00:00:00Z"),
                     version("v1b", "h1", 1, "2026-12-02T00:00:00Z")]
        with self.assertRaisesRegex(ValueError, "unique"):
            audit_hypothesis_lineage(duplicate, [])

    def test_unknown_version_and_timezone_naive_transition_rejected(self):
        rows = [version("v1", "h1", 1, "2026-12-01T00:00:00Z"),
                version("v2", "h1", 2, "2026-12-02T00:00:00Z")]
        with self.assertRaisesRegex(ValueError, "unknown hypothesis version"):
            audit_hypothesis_lineage(rows, [{
                "transition_id": "bad", "kind": "REVISION",
                "from_version_ids": ["v1"], "to_version_ids": ["missing"],
                "timestamp": "2026-12-02T00:00:00Z"}])
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            audit_hypothesis_lineage(rows, [{
                "transition_id": "bad", "kind": "REVISION",
                "from_version_ids": ["v1"], "to_version_ids": ["v2"],
                "timestamp": "2026-12-02T00:00:00"}])


    def test_restructure_targets_must_have_distinct_logical_identities(self):
        rows = [
            {"hypothesis_version_id": "a1", "hypothesis_id": "a", "version": 1,
             "created_at": "2026-12-23T09:00:00Z"},
            {"hypothesis_version_id": "b1", "hypothesis_id": "b", "version": 1,
             "created_at": "2026-12-23T09:00:00Z"},
            {"hypothesis_version_id": "c1", "hypothesis_id": "c", "version": 1,
             "created_at": "2026-12-23T10:02:00Z"},
            {"hypothesis_version_id": "c2", "hypothesis_id": "c", "version": 2,
             "created_at": "2026-12-23T10:02:00Z"},
        ]
        with self.assertRaisesRegex(ValueError, "distinct logical"):
            audit_hypothesis_lineage(rows, [{
                "transition_id": "reshape", "kind": "RESTRUCTURE",
                "from_version_ids": ["a1", "b1"], "to_version_ids": ["c1", "c2"],
                "timestamp": "2026-12-23T10:01:00Z",
            }])


    def test_version_cannot_participate_in_two_outgoing_transitions(self):
        rows = [
            version("root", "root", 1, "2026-12-01T00:00:00Z"),
            version("l", "left", 1, "2026-12-02T00:00:00Z"),
            version("r", "right", 1, "2026-12-02T00:00:00Z"),
            version("x", "extra", 1, "2026-12-02T00:00:00Z"),
        ]
        transitions = [
            {"transition_id": "split", "kind": "SPLIT", "from_version_ids": ["root"],
             "to_version_ids": ["l", "r"], "timestamp": "2026-12-02T00:00:00Z"},
            {"transition_id": "reshape", "kind": "RESTRUCTURE", "from_version_ids": ["root", "l"],
             "to_version_ids": ["r", "x"], "timestamp": "2026-12-02T00:00:00Z"},
        ]
        with self.assertRaisesRegex(ValueError, "multiple outgoing transitions"):
            audit_hypothesis_lineage(rows, transitions)

    def test_version_cannot_have_multiple_incoming_transitions(self):
        rows = [
            version("a", "a", 1, "2026-12-01T00:00:00Z"),
            version("b", "b", 1, "2026-12-01T00:00:00Z"),
            version("c", "c", 1, "2026-12-01T00:00:00Z"),
            version("d", "d", 1, "2026-12-01T00:00:00Z"),
            version("target", "target", 1, "2026-12-03T00:00:00Z"),
            version("left", "left", 1, "2026-12-03T00:00:00Z"),
        ]
        transitions = [
            {"transition_id": "merge", "kind": "MERGE", "from_version_ids": ["a", "b"],
             "to_version_ids": ["target"], "timestamp": "2026-12-02T00:00:00Z"},
            {"transition_id": "reshape", "kind": "RESTRUCTURE", "from_version_ids": ["c", "d"],
             "to_version_ids": ["target", "left"], "timestamp": "2026-12-02T00:00:00Z"},
        ]
        with self.assertRaisesRegex(ValueError, "multiple incoming transitions"):
            audit_hypothesis_lineage(rows, transitions)

    def test_transition_input_order_does_not_change_lineage_projection(self):
        rows = [
            version("a1", "a", 1, "2026-12-01T00:00:00Z"),
            version("a2", "a", 2, "2026-12-03T00:00:00Z"),
            version("b1", "b", 1, "2026-12-01T00:00:00Z"),
            version("b2", "b", 2, "2026-12-03T00:00:00Z"),
        ]
        first = [
            {"transition_id": "ra", "kind": "REVISION", "from_version_ids": ["a1"],
             "to_version_ids": ["a2"], "timestamp": "2026-12-02T00:00:00Z"},
            {"transition_id": "rb", "kind": "REVISION", "from_version_ids": ["b1"],
             "to_version_ids": ["b2"], "timestamp": "2026-12-02T00:00:00Z"},
        ]
        second = list(reversed(first))
        result_a = audit_hypothesis_lineage(rows, first)
        result_b = audit_hypothesis_lineage(rows, second)
        self.assertEqual(result_a["versions"], result_b["versions"])
        self.assertEqual(result_a["transitions"], result_b["transitions"])

if __name__ == "__main__":
    unittest.main()
