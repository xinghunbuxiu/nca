import copy
import unittest

from nca.claim_revision import (
    ClaimRevisionError, create_initial_claim, revise_claim,
)


def maintain_policy(previous, evidence, provenance):
    return {
        "action": "MAINTAIN",
        "proposition": previous["proposition"],
        "rationale": "New material does not warrant changing the current candidate.",
        "evidence_refs": [evidence[0]["evidence_id"]],
    }


def refine_policy(previous, evidence, provenance):
    return {
        "action": "REFINE",
        "proposition": "甲在限定条件下支持乙",
        "rationale": "New counterexample narrows the original scope.",
        "evidence_refs": [evidence[0]["evidence_id"]],
    }


class ClaimRevisionTests(unittest.TestCase):
    def setUp(self):
        self.initial = create_initial_claim(
            claim_id="claim-1", proposition="甲支持乙", scope="article:test"
        )
        self.evidence = [{
            "evidence_id": "e1", "provenance_root": "source:new",
            "derived_from": [],
        }]

    def test_initial_claim_is_candidate_and_digest_is_stable(self):
        self.assertEqual(self.initial["status"], "CANDIDATE")
        self.assertTrue(self.initial["revision_digest"].startswith("sha256:"))

    def test_maintain_appends_without_mutating_previous(self):
        before = copy.deepcopy(self.initial)
        result = revise_claim(
            previous=self.initial, new_evidence=self.evidence,
            policy=maintain_policy, policy_id="test", policy_version="1",
        )
        self.assertEqual(self.initial, before)
        self.assertEqual(result["revision"], 1)
        self.assertEqual(result["action"], "MAINTAIN")
        self.assertEqual(result["previous_revision_digest"], self.initial["revision_digest"])

    def test_refine_creates_new_candidate_revision(self):
        result = revise_claim(
            previous=self.initial, new_evidence=self.evidence,
            policy=refine_policy, policy_id="test", policy_version="1",
        )
        self.assertEqual(result["status"], "CANDIDATE")
        self.assertNotEqual(result["proposition"], self.initial["proposition"])

    def test_rejects_tampered_previous_revision(self):
        tampered = dict(self.initial, proposition="tampered")
        with self.assertRaisesRegex(ClaimRevisionError, "digest mismatch"):
            revise_claim(previous=tampered, new_evidence=self.evidence,
                         policy=maintain_policy, policy_id="test", policy_version="1")

    def test_rejects_missing_evidence_and_missing_policy(self):
        with self.assertRaisesRegex(ClaimRevisionError, "non-empty list"):
            revise_claim(previous=self.initial, new_evidence=[], policy=maintain_policy,
                         policy_id="test", policy_version="1")
        with self.assertRaisesRegex(ClaimRevisionError, "explicit revision policy"):
            revise_claim(previous=self.initial, new_evidence=self.evidence, policy=None,
                         policy_id="test", policy_version="1")

    def test_retract_is_terminal(self):
        def retract(previous, evidence, provenance):
            return {"action": "RETRACT", "proposition": previous["proposition"],
                    "rationale": "Direct counterevidence invalidates this candidate.",
                    "evidence_refs": ["e1"]}
        result = revise_claim(
            previous=self.initial, new_evidence=self.evidence,
            policy=retract, policy_id="test", policy_version="1",
        )
        self.assertEqual(result["status"], "RETRACTED")
        with self.assertRaisesRegex(ClaimRevisionError, "cannot be revised"):
            revise_claim(previous=result, new_evidence=self.evidence,
                         policy=maintain_policy, policy_id="test", policy_version="1")

    def test_provenance_diagnostics_do_not_claim_independence(self):
        evidence = [
            {"evidence_id": "e1", "provenance_root": "root", "derived_from": []},
            {"evidence_id": "e2", "provenance_root": "root", "derived_from": []},
        ]
        result = revise_claim(
            previous=self.initial, new_evidence=evidence,
            policy=lambda p, e, g: {"action": "MAINTAIN", "proposition": p["proposition"],
                "rationale": "Same declared root.", "evidence_refs": ["e1", "e2"]},
            policy_id="test", policy_version="1",
        )
        self.assertFalse(result["provenance"]["distinct_groups_are_proven_independent"])
        self.assertEqual(result["provenance"]["declared_group_count"], 1)

    def test_source_bound_evidence_validates_exact_excerpt_and_digest(self):
        import hashlib
        source = "第一段。新证据指出原结论存在例外。"
        start = source.index("新证据")
        evidence = [{
            "evidence_id": "bound-1", "provenance_root": "source:article-2",
            "derived_from": [], "source_id": "source:article-2",
            "source_text": source,
            "source_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
            "excerpt_start": start, "excerpt_end": len(source),
            "excerpt": source[start:],
        }]
        seen = {}
        def policy(previous, rows, provenance):
            seen["excerpt"] = rows[0]["excerpt"]
            return {"action": "SUSPEND", "proposition": previous["proposition"],
                    "rationale": "The new source introduces an unresolved exception.",
                    "evidence_refs": ["bound-1"]}
        result = revise_claim(previous=self.initial, new_evidence=evidence,
                              policy=policy, policy_id="test", policy_version="1")
        self.assertEqual(seen["excerpt"], "新证据指出原结论存在例外。")
        self.assertEqual(result["status"], "UNCERTAIN")

    def test_source_bound_evidence_rejects_tampered_excerpt(self):
        import hashlib
        source = "source text"
        evidence = [{
            "evidence_id": "bound-1", "provenance_root": "source:1",
            "derived_from": [], "source_id": "source:1",
            "source_text": source,
            "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
            "excerpt_start": 0, "excerpt_end": 6, "excerpt": "forged",
        }]
        with self.assertRaisesRegex(ClaimRevisionError, "does not match source text"):
            revise_claim(previous=self.initial, new_evidence=evidence,
                         policy=maintain_policy, policy_id="test", policy_version="1")

    def test_source_bound_evidence_rejects_digest_mismatch(self):
        source = "source text"
        evidence = [{
            "evidence_id": "bound-1", "provenance_root": "source:1",
            "derived_from": [], "source_id": "source:1",
            "source_text": source, "source_sha256": "0" * 64,
            "excerpt_start": 0, "excerpt_end": 6, "excerpt": "source",
        }]
        with self.assertRaisesRegex(ClaimRevisionError, "source digest mismatch"):
            revise_claim(previous=self.initial, new_evidence=evidence,
                         policy=maintain_policy, policy_id="test", policy_version="1")


if __name__ == "__main__":
    unittest.main()
