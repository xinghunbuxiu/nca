import hashlib
import unittest

from nca.claim_revision import create_initial_claim
from nca.article_revision_experiment import (
    CrossArticleRevisionError, run_cross_article_revision,
)


class CrossArticleRevisionTests(unittest.TestCase):
    def setUp(self):
        self.claim = create_initial_claim(
            claim_id="claim-a", proposition="所有样本均满足条件甲",
            scope="实验范围A",
        )
        self.text = "研究发现：部分样本不满足条件甲。"
        self.start = self.text.index("部分样本")

    def article(self, source_id="source-b", evidence_id="evidence-b", root=None, derived=None):
        return {
            "source_id": source_id, "source_text": self.text,
            "evidence_id": evidence_id, "excerpt_start": self.start,
            "excerpt_end": len(self.text), "excerpt": self.text[self.start:],
            "provenance_root": root or source_id,
            "derived_from": derived or [],
        }

    def assessor(self, claim, evidence):
        return {"relation": "COUNTERS",
                "rationale": "The cited excerpt reports a counterexample."}

    def policy(self, previous, evidence, provenance, assessments):
        self.last_policy_assessments = assessments
        if all(item["relation"] == "SUPPORTS" for item in assessments):
            return {"action": "MAINTAIN", "proposition": previous["proposition"],
                    "rationale": "New evidence is consistent with the current claim.",
                    "evidence_refs": [evidence[0]["evidence_id"]]}
        return {"action": "REFINE",
                "proposition": "部分样本可能不满足条件甲",
                "rationale": "A source-bound counterexample narrows the claim.",
                "evidence_refs": [evidence[0]["evidence_id"]]}

    def run_experiment(self, articles=None, assessor=None, policy=None):
        return run_cross_article_revision(
            previous_claim=self.claim, articles=articles or [self.article()],
            assessor=assessor or self.assessor,
            revision_policy=policy or self.policy,
            policy_id="fixture-policy", policy_version="1",
        )

    def test_counterexample_triggers_source_bound_refinement(self):
        result = self.run_experiment()
        self.assertEqual(result["assessments"][0]["relation"], "COUNTERS")
        self.assertEqual(result["revision"]["action"], "REFINE")
        self.assertEqual(result["revision"]["revision"], 1)
        self.assertEqual(result["revision"]["previous_revision_digest"],
                         self.claim["revision_digest"])
        self.assertEqual(result["source_manifest"][0]["source_sha256"],
                         hashlib.sha256(self.text.encode()).hexdigest())
        self.assertFalse(result["truth_verified"])

    def test_supporting_evidence_maintains_claim(self):
        def supports(claim, evidence):
            return {"relation": "SUPPORTS", "rationale": "The excerpt is consistent."}
        result = self.run_experiment(assessor=supports)
        self.assertEqual(result["revision"]["action"], "MAINTAIN")
        self.assertEqual(result["revision"]["proposition"], self.claim["proposition"])

    def test_revision_policy_receives_candidate_relation_assessments(self):
        result = self.run_experiment()
        self.assertEqual(self.last_policy_assessments[0]["relation"], "COUNTERS")
        self.assertEqual(self.last_policy_assessments[0]["status"], "CANDIDATE")
        self.assertEqual(result["revision"]["action"], "REFINE")

    def test_same_provenance_root_is_not_independent_confirmation(self):
        rows = [self.article("source-b", "e-b"),
                self.article("source-c", "e-c", root="source-b", derived=["e-b"])]
        result = self.run_experiment(articles=rows)
        self.assertFalse(result["revision"]["provenance"]["distinct_groups_are_proven_independent"])
        self.assertEqual(result["revision"]["provenance"]["declared_group_count"], 1)

    def test_invalid_excerpt_is_rejected_before_assessment(self):
        row = self.article()
        row["excerpt"] = "伪造内容"
        with self.assertRaisesRegex(CrossArticleRevisionError, "does not match source"):
            self.run_experiment([row])

    def test_assessor_cannot_emit_unknown_relation(self):
        def invalid(claim, evidence):
            return {"relation": "PROVES", "rationale": "No"}
        with self.assertRaisesRegex(CrossArticleRevisionError, "unsupported relation"):
            self.run_experiment(assessor=invalid)

    def test_unresolved_evidence_can_suspend_claim(self):
        def unresolved(claim, evidence):
            return {"relation": "UNRESOLVED", "rationale": "Evidence is ambiguous."}
        def suspend(previous, evidence, provenance, assessments):
            return {"action": "SUSPEND", "proposition": previous["proposition"],
                    "rationale": "The new evidence is unresolved.",
                    "evidence_refs": [evidence[0]["evidence_id"]]}
        result = self.run_experiment(assessor=unresolved, policy=suspend)
        self.assertEqual(result["assessments"][0]["relation"], "UNRESOLVED")
        self.assertEqual(result["revision"]["status"], "UNCERTAIN")


if __name__ == "__main__":
    unittest.main()
