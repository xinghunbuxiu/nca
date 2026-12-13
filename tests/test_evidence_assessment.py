import unittest

from nca.evidence_assessment import (
    ClaimEvidence, EvidenceAggregator, EvidenceKind, EvidencePolarity, EvidenceStatus,
)


def evidence(evidence_id, *, origins, source="speaker-1",
             polarity=EvidencePolarity.SUPPORTS, kind=EvidenceKind.COMMUNICATION):
    return ClaimEvidence(evidence_id, "claim-1", source, origins, kind, polarity)


class EvidenceAggregatorTests(unittest.TestCase):
    def test_repeated_statements_from_one_origin_count_once(self):
        aggregator = EvidenceAggregator()
        for index in range(3):
            result = aggregator.observe(evidence(f"e{index}", origins=("event-A",)))
        self.assertEqual(result.supporting_groups, 1)
        self.assertEqual(result.status, EvidenceStatus.INSUFFICIENT)

    def test_distinct_origins_can_support_a_claim(self):
        aggregator = EvidenceAggregator()
        aggregator.observe(evidence("e1", origins=("observation-A",), source="self"))
        result = aggregator.observe(evidence("e2", origins=("observation-B",), source="self",
                                             kind=EvidenceKind.DIRECT_PERCEPTION))
        self.assertEqual(result.supporting_groups, 2)
        self.assertEqual(result.status, EvidenceStatus.SUPPORTED)

    def test_overlapping_multi_origin_sets_merge_transitively(self):
        aggregator = EvidenceAggregator()
        aggregator.observe(evidence("e1", origins=("A", "B")))
        aggregator.observe(evidence("e2", origins=("B", "C")))
        result = aggregator.observe(evidence("e3", origins=("C", "D")))
        self.assertEqual(result.supporting_groups, 1)
        self.assertEqual(result.status, EvidenceStatus.INSUFFICIENT)
        self.assertEqual(result.groups[0].origin_event_ids, ("A", "B", "C", "D"))

    def test_missing_provenance_never_counts_as_independent_support(self):
        aggregator = EvidenceAggregator()
        aggregator.observe(evidence("e1", origins=()))
        result = aggregator.observe(evidence("e2", origins=()))
        self.assertEqual(result.supporting_groups, 0)
        self.assertEqual(result.status, EvidenceStatus.INSUFFICIENT)
        self.assertEqual(result.insufficient_groups, 1)

    def test_conflicting_records_inside_one_origin_are_conflicted(self):
        aggregator = EvidenceAggregator(minimum_independent_groups=1)
        aggregator.observe(evidence("e1", origins=("same-event",)))
        result = aggregator.observe(evidence("e2", origins=("same-event",), source="observer-2",
                                             polarity=EvidencePolarity.REFUTES,
                                             kind=EvidenceKind.DIRECT_PERCEPTION))
        self.assertEqual(result.conflicting_groups, 1)
        self.assertEqual(result.status, EvidenceStatus.CONFLICTED)

    def test_independent_support_and_refutation_remain_conflicted(self):
        aggregator = EvidenceAggregator(minimum_independent_groups=1)
        aggregator.observe(evidence("e1", origins=("source-A",)))
        result = aggregator.observe(evidence("e2", origins=("source-B",),
                                             polarity=EvidencePolarity.REFUTES))
        self.assertEqual(result.status, EvidenceStatus.CONFLICTED)

    def test_duplicate_evidence_ids_are_rejected(self):
        aggregator = EvidenceAggregator()
        item = evidence("e1", origins=("g1",))
        aggregator.observe(item)
        with self.assertRaises(ValueError):
            aggregator.observe(item)

    def test_invalid_configuration_and_fields_are_rejected(self):
        with self.assertRaises(ValueError):
            EvidenceAggregator(minimum_independent_groups=0)
        with self.assertRaises(ValueError):
            ClaimEvidence("", "claim", "source", ("origin",),
                          EvidenceKind.COMMUNICATION, EvidencePolarity.SUPPORTS)
        with self.assertRaises(ValueError):
            ClaimEvidence("e", "claim", "source", ("origin", "origin"),
                          EvidenceKind.COMMUNICATION, EvidencePolarity.SUPPORTS)


if __name__ == "__main__":
    unittest.main()
