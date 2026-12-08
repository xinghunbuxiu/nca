import unittest

from nca.claim_adjudication import (
    ClaimAdjudicationError, assess_evidence, adjudicate_claim,
)


CLAIM = {"proposition": "A causes B", "scope": "sample"}
EVIDENCE = [
    {"evidence_id": "e1", "provenance_root": "paper:1", "derived_from": []},
    {"evidence_id": "e2", "provenance_root": "paper:1", "derived_from": []},
]


def evaluator(claim, item):
    return {
        "assessment_id": "assessment:" + item["evidence_id"],
        "evidence_id": item["evidence_id"], "quality": 0.8, "relevance": 0.9,
        "limitations": [], "contradictions": [], "missing_information": [],
        "rationale": "Deterministic test evaluator",
    }


def assessments():
    return assess_evidence(claim=CLAIM, evidence=EVIDENCE, evaluator=evaluator,
                           evaluator_id="fake", evaluator_version="1")


class ClaimAdjudicationTests(unittest.TestCase):
    def test_assessment_requires_explicit_evaluator_and_checks_shape(self):
        with self.assertRaises(ClaimAdjudicationError):
            assess_evidence(claim=CLAIM, evidence=EVIDENCE, evaluator=None,
                            evaluator_id="fake", evaluator_version="1")
        with self.assertRaisesRegex(ClaimAdjudicationError, "invalid assessment"):
            assess_evidence(claim=CLAIM, evidence=EVIDENCE,
                            evaluator=lambda *_: {}, evaluator_id="fake",
                            evaluator_version="1")

    def test_same_origin_is_not_counted_as_two_independent_sources(self):
        result = adjudicate_claim(
            claim=CLAIM, evidence=EVIDENCE, assessments=assessments(),
            adjudicator=lambda claim, rows, groups: {
                "verdict": "ACCEPTED", "rationale": "Policy accepted",
                "evidence_refs": ["e1", "e2"], "missing_information": [],
            }, policy_id="fake-policy", policy_version="1",
        )
        self.assertEqual(result["verdict"], "ACCEPTED")
        self.assertEqual(result["provenance"]["declared_group_count"], 1)
        self.assertFalse(result["distinct_groups_are_proven_independent"])
        self.assertEqual(result["policy"]["version"], "1")

    def test_adjudicator_cannot_reference_unknown_evidence(self):
        with self.assertRaisesRegex(ClaimAdjudicationError, "unknown IDs"):
            adjudicate_claim(
                claim=CLAIM, evidence=EVIDENCE, assessments=assessments(),
                adjudicator=lambda *_: {
                    "verdict": "ACCEPTED", "rationale": "x",
                    "evidence_refs": ["missing"], "missing_information": [],
                }, policy_id="p", policy_version="1",
            )

    def test_needs_more_evidence_requires_gap_description(self):
        with self.assertRaisesRegex(ClaimAdjudicationError, "requires missing_information"):
            adjudicate_claim(
                claim=CLAIM, evidence=EVIDENCE, assessments=assessments(),
                adjudicator=lambda *_: {
                    "verdict": "NEEDS_MORE_EVIDENCE", "rationale": "x",
                    "evidence_refs": [], "missing_information": [],
                }, policy_id="p", policy_version="1",
            )

    def test_every_evidence_item_must_be_assessed_once(self):
        with self.assertRaisesRegex(ClaimAdjudicationError, "exactly one"):
            adjudicate_claim(
                claim=CLAIM, evidence=EVIDENCE, assessments=assessments()[:1],
                adjudicator=lambda *_: {}, policy_id="p", policy_version="1",
            )


if __name__ == "__main__":
    unittest.main()
