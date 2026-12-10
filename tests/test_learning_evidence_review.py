import unittest

from nca.learning_evidence_review import CriterionEvidenceBundle, review_learning_evidence


def evaluator(claim, evidence):
    return {
        "assessment_id": "assessment:" + evidence["evidence_id"],
        "evidence_id": evidence["evidence_id"],
        "quality": 0.9,
        "relevance": 0.9,
        "limitations": [],
        "contradictions": [],
        "missing_information": [],
        "rationale": "Evidence directly addresses the scoped claim.",
    }


def adjudicator_for(verdict):
    def adjudicator(claim, assessments, provenance):
        refs = [item["evidence_id"] for item in assessments]
        return {
            "verdict": verdict,
            "rationale": "Decision follows the declared policy and evidence review.",
            "evidence_refs": refs,
            "missing_information": ["additional independent source"] if verdict == "NEEDS_MORE_EVIDENCE" else [],
        }
    return adjudicator


def bundle(evidence):
    return CriterionEvidenceBundle(
        criterion_id="criterion-1",
        claim={"claim_id": "claim-1", "proposition": "A scoped proposition"},
        evidence=tuple(evidence),
    )


def evidence(evidence_id, root, derived_from=()):
    return {
        "evidence_id": evidence_id,
        "provenance_root": root,
        "derived_from": list(derived_from),
        "source_text": "A source excerpt",
    }


class LearningEvidenceReviewTests(unittest.TestCase):
    def review(self, verdict, evidence_rows):
        return review_learning_evidence(
            bundles=(bundle(evidence_rows),),
            evaluator=evaluator,
            evaluator_id="reviewer-model",
            evaluator_version="1",
            adjudicator=adjudicator_for(verdict),
            policy_id="claim-policy",
            policy_version="1",
        )[0]

    def test_accepted_claim_becomes_support_assessment(self):
        result = self.review("ACCEPTED", [evidence("e1", "root-1")])
        self.assertEqual(result.assessment.outcome, "SUPPORTS")
        self.assertEqual(result.assessment.evidence_ids, ("e1",))
        self.assertFalse(result.adjudication["distinct_groups_are_proven_independent"])

    def test_rejected_claim_becomes_challenge_assessment(self):
        result = self.review("REJECTED", [evidence("e1", "root-1")])
        self.assertEqual(result.assessment.outcome, "CHALLENGES")

    def test_uncertain_and_missing_evidence_remain_partial(self):
        for verdict in ("UNCERTAIN", "NEEDS_MORE_EVIDENCE"):
            result = self.review(verdict, [evidence("e1", "root-1")])
            self.assertEqual(result.assessment.outcome, "PARTIAL")

    def test_derived_sources_are_grouped_and_not_counted_as_independent(self):
        result = self.review("ACCEPTED", [
            evidence("e1", "root-1"),
            evidence("e2", "root-2", ("e1",)),
        ])
        roots = {item.provenance_root for item in result.evidence_lineage}
        self.assertEqual(len(roots), 1)

    def test_duplicate_evidence_across_criteria_is_rejected(self):
        rows = (
            bundle([evidence("e1", "root-1")]),
            CriterionEvidenceBundle(
                criterion_id="criterion-2",
                claim={"claim_id": "claim-2"},
                evidence=(evidence("e1", "root-1"),),
            ),
        )
        with self.assertRaisesRegex(ValueError, "unique across"):
            review_learning_evidence(
                bundles=rows, evaluator=evaluator, evaluator_id="e", evaluator_version="1",
                adjudicator=adjudicator_for("ACCEPTED"), policy_id="p", policy_version="1",
            )

    def test_missing_provenance_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "provenance_root"):
            self.review("ACCEPTED", [{"evidence_id": "e1"}])


if __name__ == "__main__":
    unittest.main()
