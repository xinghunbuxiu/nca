import unittest

from nca.lineage import EvidenceRecord, LineageError, analyze_claim, validate_lineage


class EvidenceLineageTests(unittest.TestCase):
    def r(self, evidence_id, source, claim="claim-1", kind="OBSERVATION", parents=()):
        return EvidenceRecord(evidence_id, source, claim, kind, tuple(parents))

    def test_one_observation_is_one_origin(self):
        report = analyze_claim([self.r("a1", "source-A")], "claim-1")
        self.assertEqual(report.status, "SINGLE_ORIGIN")
        self.assertEqual(report.origin_sources, ("source-A",))
        self.assertFalse(report.independence_proven)

    def test_copy_does_not_create_new_origin(self):
        records = [self.r("a1", "source-A"),
                   self.r("b1", "source-B", kind="COPY", parents=("a1",))]
        report = analyze_claim(records, "claim-1")
        self.assertEqual((report.publisher_count, report.origin_source_count), (2, 1))
        self.assertEqual(report.status, "SINGLE_ORIGIN")

    def test_transitive_copy_chain_still_one_origin(self):
        records = [self.r("a1", "A"),
                   self.r("b1", "B", kind="COPY", parents=("a1",)),
                   self.r("c1", "C", kind="COPY", parents=("b1",))]
        self.assertEqual(analyze_claim(records, "claim-1").origin_source_count, 1)

    def test_distinct_declared_observations_are_two_origins_not_proven_independent(self):
        records = [self.r("a1", "A"), self.r("b1", "B")]
        report = analyze_claim(records, "claim-1")
        self.assertEqual(report.status, "MULTIPLE_DECLARED_ORIGINS")
        self.assertEqual(report.origin_sources, ("A", "B"))
        self.assertFalse(report.independence_proven)

    def test_copy_plus_second_observation_counts_two_roots(self):
        records = [self.r("a1", "A"),
                   self.r("b1", "B", kind="COPY", parents=("a1",)),
                   self.r("c1", "C")]
        report = analyze_claim(records, "claim-1")
        self.assertEqual((report.publisher_count, report.origin_source_count), (3, 2))

    def test_derivation_inherits_origins_but_does_not_add_one(self):
        records = [self.r("a1", "A", claim="premise-A"),
                   self.r("b1", "B", claim="claim-1", kind="DERIVATION", parents=("a1",))]
        report = analyze_claim(records, "claim-1")
        self.assertEqual(report.origin_sources, ("A",))
        self.assertEqual(report.publisher_count, 1)

    def test_multi_parent_copy_inherits_both_roots(self):
        records = [self.r("a1", "A"), self.r("b1", "B"),
                   self.r("c1", "C", kind="COPY", parents=("a1", "b1"))]
        report = analyze_claim(records, "claim-1")
        self.assertEqual(report.origin_sources, ("A", "B"))
        self.assertEqual(report.publisher_count, 3)

    def test_same_source_multiple_observations_deduplicated_at_source_level(self):
        records = [self.r("a1", "A"), self.r("a2", "A")]
        report = analyze_claim(records, "claim-1")
        self.assertEqual(report.evidence_count, 2)
        self.assertEqual(report.origin_source_count, 1)

    def test_unrelated_claim_is_not_counted(self):
        records = [self.r("a1", "A"),
                   self.r("b1", "B", claim="other-claim")]
        report = analyze_claim(records, "claim-1")
        self.assertEqual(report.evidence_count, 1)
        self.assertEqual(report.origin_sources, ("A",))

    def test_no_evidence_is_explicit(self):
        self.assertEqual(analyze_claim([], "claim-1").status, "NO_EVIDENCE")

    def test_missing_parent_rejected(self):
        with self.assertRaisesRegex(LineageError, "missing parent"):
            validate_lineage([self.r("b1", "B", kind="COPY", parents=("missing",))])

    def test_cycle_rejected(self):
        records = [self.r("a1", "A", kind="DERIVATION", parents=("b1",)),
                   self.r("b1", "B", kind="DERIVATION", parents=("a1",))]
        with self.assertRaisesRegex(LineageError, "cycle"):
            validate_lineage(records)

    def test_copy_with_different_claim_rejected(self):
        records = [self.r("a1", "A", claim="claim-A"),
                   self.r("b1", "B", claim="claim-B", kind="COPY", parents=("a1",))]
        with self.assertRaisesRegex(LineageError, "claim mismatch"):
            validate_lineage(records)

    def test_duplicate_evidence_id_rejected(self):
        with self.assertRaisesRegex(LineageError, "duplicate evidence_id"):
            validate_lineage([self.r("a1", "A"), self.r("a1", "B")])

    def test_unknown_ancestry_is_not_treated_as_observation(self):
        report = analyze_claim([self.r("u1", "unknown-source", kind="UNKNOWN")], "claim-1")
        self.assertEqual(report.status, "INCOMPLETE_LINEAGE")
        self.assertEqual(report.origin_source_count, 0)
        self.assertEqual(report.unknown_lineage_count, 1)

    def test_copy_of_unknown_ancestry_remains_incomplete(self):
        records = [self.r("u1", "A", kind="UNKNOWN"),
                   self.r("b1", "B", kind="COPY", parents=("u1",))]
        report = analyze_claim(records, "claim-1")
        self.assertEqual(report.status, "INCOMPLETE_LINEAGE")
        self.assertEqual(report.origin_source_count, 0)
        self.assertEqual(report.publisher_count, 2)
        self.assertEqual(report.unknown_lineage_count, 2)

    def test_known_and_unknown_origins_remain_incomplete(self):
        records = [self.r("a1", "A"), self.r("u1", "B", kind="UNKNOWN")]
        report = analyze_claim(records, "claim-1")
        self.assertEqual(report.status, "INCOMPLETE_LINEAGE")
        self.assertEqual(report.origin_sources, ("A",))
        self.assertEqual(report.unknown_lineage_count, 1)

    def test_observation_cannot_claim_parent(self):
        with self.assertRaisesRegex(LineageError, "cannot have parents"):
            validate_lineage([self.r("a1", "A", parents=("b1",)),
                              self.r("b1", "B")])


if __name__ == "__main__":
    unittest.main()
