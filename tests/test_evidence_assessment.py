import unittest

from nca.evidence_assessment import (
    ClaimEvidence,
    EvidenceAggregator,
    EvidenceKind,
    EvidencePolarity,
    EvidenceStatus,
)


def evidence(
    evidence_id, *, group, source="speaker-1",
    polarity=EvidencePolarity.SUPPORTS,
    kind=EvidenceKind.COMMUNICATION,
):
    return ClaimEvidence(
        evidence_id=evidence_id,
        claim_id="claim-1",
        source_id=source,
        dependence_group=group,
        kind=kind,
        polarity=polarity,
    )


class EvidenceAggregatorTests(unittest.TestCase):
    def test_repeated_statements_from_one_dependence_group_count_once(self):
        aggregator = EvidenceAggregator(minimum_independent_groups=2)
        aggregator.observe(evidence("e1", group="same-testimony"))
        result = aggregator.observe(evidence("e2", group="same-testimony"))
        result = aggregator.observe(evidence("e3", group="same-testimony"))
        self.assertEqual(result.supporting_groups, 1)
        self.assertEqual(result.status, EvidenceStatus.INSUFFICIENT)

    def test_distinct_declared_groups_can_support_a_claim(self):
        aggregator = EvidenceAggregator(minimum_independent_groups=2)
        aggregator.observe(evidence("e1", group="observation-A", source="self"))
        result = aggregator.observe(evidence(
            "e2", group="observation-B", source="self",
            kind=EvidenceKind.DIRECT_PERCEPTION,
        ))
        self.assertEqual(result.supporting_groups, 2)
        self.assertEqual(result.status, EvidenceStatus.SUPPORTED)

    def test_conflicting_records_inside_one_group_do_not_double_count(self):
        aggregator = EvidenceAggregator(minimum_independent_groups=1)
        aggregator.observe(evidence("e1", group="same-event"))
        result = aggregator.observe(evidence(
            "e2", group="same-event", source="observer-2",
            polarity=EvidencePolarity.REFUTES,
            kind=EvidenceKind.DIRECT_PERCEPTION,
        ))
        self.assertEqual(result.conflicting_groups, 1)
        self.assertEqual(result.supporting_groups, 0)
        self.assertEqual(result.status, EvidenceStatus.CONFLICTED)

    def test_independent_support_and_refutation_remain_conflicted(self):
        aggregator = EvidenceAggregator(minimum_independent_groups=1)
        aggregator.observe(evidence("e1", group="source-A"))
        result = aggregator.observe(evidence(
            "e2", group="source-B",
            polarity=EvidencePolarity.REFUTES,
        ))
        self.assertEqual(result.status, EvidenceStatus.CONFLICTED)
        self.assertEqual(result.supporting_groups, 1)
        self.assertEqual(result.refuting_groups, 1)

    def test_refuting_evidence_requires_independent_groups(self):
        aggregator = EvidenceAggregator(minimum_independent_groups=2)
        aggregator.observe(evidence(
            "e1", group="refutation-A",
            polarity=EvidencePolarity.REFUTES,
        ))
        result = aggregator.observe(evidence(
            "e2", group="refutation-B", source="observer-2",
            polarity=EvidencePolarity.REFUTES,
            kind=EvidenceKind.DIRECT_PERCEPTION,
        ))
        self.assertEqual(result.status, EvidenceStatus.REFUTED)

    def test_unrelated_claims_do_not_mix_evidence(self):
        aggregator = EvidenceAggregator(minimum_independent_groups=1)
        aggregator.observe(evidence("e1", group="g1"))
        other = ClaimEvidence(
            "e2", "claim-2", "source", "g1",
            EvidenceKind.DIRECT_PERCEPTION, EvidencePolarity.REFUTES,
        )
        result = aggregator.observe(other)
        self.assertEqual(result.claim_id, "claim-2")
        self.assertEqual(result.status, EvidenceStatus.REFUTED)
        self.assertEqual(aggregator.assess("claim-1").status, EvidenceStatus.SUPPORTED)

    def test_duplicate_evidence_ids_are_rejected(self):
        aggregator = EvidenceAggregator()
        item = evidence("e1", group="g1")
        aggregator.observe(item)
        with self.assertRaises(ValueError):
            aggregator.observe(item)

    def test_invalid_configuration_and_fields_are_rejected(self):
        with self.assertRaises(ValueError):
            EvidenceAggregator(minimum_independent_groups=0)
        with self.assertRaises(ValueError):
            ClaimEvidence(
                "", "claim", "source", "group",
                EvidenceKind.COMMUNICATION, EvidencePolarity.SUPPORTS,
            )


if __name__ == "__main__":
    unittest.main()
