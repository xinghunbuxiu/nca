import unittest

from nca.lineage import EvidenceRecord, analyze_claim
from experiments.evaluate_lineage_aware_attribute_evidence import (
    SCENARIOS, SEEDS, evaluate_case, make_dataset, resolve_field,
)


class LineageAwareAttributeEvidenceTests(unittest.TestCase):
    def test_protocol_matrix(self):
        self.assertEqual(len(SCENARIOS), 8)
        self.assertEqual(len(SEEDS), 8)

    def test_copied_publishers_share_one_declared_origin(self):
        records, values, _, _ = make_dataset(121, "copied_reposts")
        resolved = resolve_field(records, values, "left", "function")
        self.assertEqual(resolved["status"], "SINGLE_ROOT_CANDIDATE")
        self.assertEqual(resolved["declared_origin_count"], 1)
        self.assertEqual(resolved["publisher_count"], 3)

    def test_independent_declared_roots_are_not_proven_independent(self):
        records, values, _, _ = make_dataset(121, "independent_roots_agree")
        resolved = resolve_field(records, values, "left", "function")
        self.assertEqual(resolved["status"], "MULTI_DECLARED_ROOT_CANDIDATE")
        self.assertEqual(resolved["declared_origin_count"], 2)
        self.assertFalse(resolved["independence_proven"])

    def test_unknown_lineage_is_not_counted_as_origin(self):
        records, values, _, _ = make_dataset(121, "unknown_lineage")
        resolved = resolve_field(records, values, "left", "function")
        self.assertEqual(resolved["status"], "UNKNOWN_PROVENANCE")
        self.assertEqual(resolved["declared_origin_count"], 0)

    def test_conflicting_origin_claims_remain_conflict(self):
        records, values, _, _ = make_dataset(121, "conflicting_origins")
        resolved = resolve_field(records, values, "left", "function")
        self.assertEqual(resolved["status"], "CONFLICT")
        self.assertEqual(evaluate_case(121, "conflicting_origins")["decision"]["status"],
                         "UNKNOWN_CONFLICT")

    def test_missing_fields_remain_insufficient(self):
        result = evaluate_case(121, "missing_fields")
        self.assertEqual(result["decision"]["status"], "UNKNOWN_INSUFFICIENT")

    def test_spoofed_source_ids_do_not_prove_real_independence(self):
        result = evaluate_case(121, "declared_roots_spoofed_identity")
        self.assertEqual(result["decision"]["status"], "SAME_CANDIDATE")
        self.assertEqual(result["actual_actor_count_for_evaluation_only"], 8)
        self.assertFalse(result["decision"]["all_independence_proven"])

    def test_evaluation_is_deterministic(self):
        self.assertEqual(evaluate_case(123, "copied_reposts"),
                         evaluate_case(123, "copied_reposts"))


if __name__ == "__main__":
    unittest.main()
