import unittest

from nca.acquisition_challenge import (
    ChallengeVerifier, create_response, issue_challenge, make_commitment, verify_reveal,
)

VERIFIER_SECRET = b"v" * 32
COLLECTOR_SECRET = b"c" * 32
KEYS = {"key-a": ("collector-a", COLLECTOR_SECRET)}


def fixture(nonce="nonce-001", expires="2026-12-10"):
    challenge = issue_challenge(
        challenge_id="challenge-001", nonce=nonce, claim_id="claim-1",
        scope="leaf-observation", issued_at="2026-12-01", expires_at=expires,
        verifier_key_id="verifier-1", verifier_secret=VERIFIER_SECRET,
    )
    response = create_response(
        challenge, collector_id="collector-a", key_id="key-a",
        response_id="response-1", sequence=1, observed_at="2026-12-02",
        payload={"leaf": "oak", "color": "green"}, upstream_ref="field-camera-1",
        collector_secret=COLLECTOR_SECRET,
    )
    return challenge, response


class AcquisitionChallengeTests(unittest.TestCase):
    def verifier(self):
        return ChallengeVerifier(VERIFIER_SECRET, "verifier-1", KEYS)

    def test_fresh_challenge_and_bound_response_validate(self):
        challenge, response = fixture()
        result = self.verifier().verify(challenge, response, "2026-12-02")
        self.assertEqual(result["status"], "VALID_FRESH_BOUND_RESPONSE")
        self.assertTrue(result["freshness_validated"])
        self.assertTrue(result["response_binding_validated"])
        self.assertFalse(result["acquisition_independence_proven"])

    def test_consumed_challenge_cannot_be_replayed(self):
        challenge, response = fixture()
        verifier = self.verifier()
        self.assertEqual(verifier.verify(challenge, response, "2026-12-02")["status"],
                         "VALID_FRESH_BOUND_RESPONSE")
        self.assertEqual(verifier.verify(challenge, response, "2026-12-02")["status"],
                         "REPLAY_DETECTED")

    def test_expired_challenge_is_rejected(self):
        challenge, response = fixture(expires="2026-12-01")
        result = self.verifier().verify(challenge, response, "2026-12-02")
        self.assertEqual(result["status"], "CHALLENGE_EXPIRED")

    def test_wrong_nonce_or_claim_is_rejected(self):
        challenge, response = fixture()
        from dataclasses import replace
        altered = replace(response, nonce="old-nonce")
        result = self.verifier().verify(challenge, altered, "2026-12-02")
        self.assertEqual(result["status"], "CHALLENGE_BINDING_MISMATCH")

    def test_wrong_scope_is_rejected(self):
        challenge, response = fixture()
        from dataclasses import replace
        altered = replace(response, scope="different-scope")
        result = self.verifier().verify(challenge, altered, "2026-12-02")
        self.assertEqual(result["status"], "CHALLENGE_BINDING_MISMATCH")

    def test_payload_tampering_is_rejected(self):
        challenge, response = fixture()
        from dataclasses import replace
        altered = replace(response, payload={"leaf": "maple"})
        result = self.verifier().verify(challenge, altered, "2026-12-02")
        self.assertEqual(result["status"], "PAYLOAD_HASH_MISMATCH")

    def test_commit_reveal_accepts_original_and_rejects_changed_response(self):
        challenge, response = fixture()
        commitment = make_commitment(response, "salt-1", COLLECTOR_SECRET)
        self.assertTrue(verify_reveal(commitment, response, COLLECTOR_SECRET))
        from dataclasses import replace
        changed = replace(response, payload={"leaf": "maple"})
        self.assertFalse(verify_reveal(commitment, changed, COLLECTOR_SECRET))

    def test_paired_hidden_worlds_have_same_verifier_output(self):
        challenge, response = fixture()
        # Hidden actor/upstream maps are evaluator-only and never passed to verify().
        hidden_worlds = (
            {"collector-a": "actor-a", "upstream": "feed-a"},
            {"collector-a": "one-controller", "upstream": "shared-feed"},
        )
        outputs = []
        for _hidden in hidden_worlds:
            outputs.append(self.verifier().verify(challenge, response, "2026-12-02"))
        self.assertEqual(outputs[0], outputs[1])
        self.assertFalse(outputs[0]["acquisition_independence_proven"])

    def test_fresh_nonce_does_not_prove_different_actors_or_upstreams(self):
        challenge_a, response_a = fixture("fresh-a")
        challenge_b, response_b = fixture("fresh-b")
        verifier_a = self.verifier()
        verifier_b = self.verifier()
        a = verifier_a.verify(challenge_a, response_a, "2026-12-02")
        b = verifier_b.verify(challenge_b, response_b, "2026-12-02")
        self.assertTrue(a["freshness_validated"] and b["freshness_validated"])
        self.assertFalse(a["acquisition_independence_proven"])
        self.assertFalse(b["acquisition_independence_proven"])


if __name__ == "__main__":
    unittest.main()
