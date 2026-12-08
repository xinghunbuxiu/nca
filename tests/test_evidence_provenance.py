import unittest

from nca.evidence_provenance import (
    EvidenceProvenanceError, group_evidence_provenance,
)


class EvidenceProvenanceTests(unittest.TestCase):
    def test_same_root_is_one_shared_provenance_group(self):
        result = group_evidence_provenance([
            {"evidence_id": "e1", "provenance_root": "paper:A", "derived_from": []},
            {"evidence_id": "e2", "provenance_root": "paper:A", "derived_from": []},
        ])
        self.assertEqual(result["declared_group_count"], 1)
        self.assertEqual(result["groups"][0]["independence_status"], "SHARED_PROVENANCE")
        self.assertFalse(result["distinct_groups_are_proven_independent"])

    def test_transitive_derivation_merges_different_roots(self):
        result = group_evidence_provenance([
            {"evidence_id": "raw", "provenance_root": "dataset:one", "derived_from": []},
            {"evidence_id": "summary", "provenance_root": "model:two", "derived_from": ["raw"]},
            {"evidence_id": "agent-copy", "provenance_root": "agent:three", "derived_from": ["summary"]},
        ])
        self.assertEqual(result["declared_group_count"], 1)
        self.assertEqual(result["groups"][0]["evidence_ids"], ["agent-copy", "raw", "summary"])
        self.assertEqual(result["groups"][0]["independence_status"], "SHARED_PROVENANCE")

    def test_distinct_roots_are_only_declared_separate_not_verified(self):
        result = group_evidence_provenance([
            {"evidence_id": "e1", "provenance_root": "source:one", "derived_from": []},
            {"evidence_id": "e2", "provenance_root": "source:two", "derived_from": []},
        ])
        self.assertEqual(result["declared_group_count"], 2)
        self.assertTrue(all(
            group["independence_status"] == "DECLARED_SEPARATE_UNVERIFIED"
            for group in result["groups"]
        ))
        self.assertFalse(result["distinct_groups_are_proven_independent"])

    def test_unknown_parent_is_rejected(self):
        with self.assertRaisesRegex(EvidenceProvenanceError, "unknown derived_from"):
            group_evidence_provenance([
                {"evidence_id": "e1", "provenance_root": "source:one",
                 "derived_from": ["missing"]},
            ])

    def test_cycle_is_rejected(self):
        with self.assertRaisesRegex(EvidenceProvenanceError, "cycle"):
            group_evidence_provenance([
                {"evidence_id": "e1", "provenance_root": "source:one", "derived_from": ["e2"]},
                {"evidence_id": "e2", "provenance_root": "source:two", "derived_from": ["e1"]},
            ])

    def test_duplicate_ids_and_duplicate_parents_are_rejected(self):
        with self.assertRaisesRegex(EvidenceProvenanceError, "duplicate evidence_id"):
            group_evidence_provenance([
                {"evidence_id": "e1", "provenance_root": "source:one", "derived_from": []},
                {"evidence_id": "e1", "provenance_root": "source:two", "derived_from": []},
            ])
        with self.assertRaisesRegex(EvidenceProvenanceError, "duplicates"):
            group_evidence_provenance([
                {"evidence_id": "e1", "provenance_root": "source:one", "derived_from": []},
                {"evidence_id": "e2", "provenance_root": "source:two",
                 "derived_from": ["e1", "e1"]},
            ])


if __name__ == "__main__":
    unittest.main()
