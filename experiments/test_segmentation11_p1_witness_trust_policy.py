import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from segmentation11_p1_witness_trust_policy import (
    SCHEMA, _canonical, _sha, authorize_new_evaluator_release,
    public_key_fingerprint, verify_trust_policy,
)


class WitnessTrustPolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.private = self.root / "root-private.pem"
        self.public = self.root / "root-public.pem"
        subprocess.run(["openssl", "genpkey", "-algorithm", "RSA",
                        "-pkeyopt", "rsa_keygen_bits:2048", "-out", str(self.private)],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        subprocess.run(["openssl", "pkey", "-in", str(self.private), "-pubout",
                        "-out", str(self.public)], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.root_pin = public_key_fingerprint(self.public)
        self.witness_fp = "a" * 64
        self.policy_path = self.root / "policy.json"
        self.signature_path = self.root / "policy.sig"
        self.policy = {"schema": SCHEMA, "generation": 1, "sequence": 1,
                       "witnesses": [{"identity": "witness-A",
                                      "public_key_sha256": self.witness_fp,
                                      "status": "ACTIVE"}]}
        self._write_signed_policy(self.policy)
        self.policy_pin = _sha(self.policy_path.read_bytes())

    def tearDown(self):
        self.tmp.cleanup()

    def _write_signed_policy(self, policy):
        raw = _canonical(policy) + b"\n"
        self.policy_path.write_bytes(raw)
        unsigned = self.root / "unsigned-policy.json"
        unsigned.write_bytes(raw)
        subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(self.private),
                        "-out", str(self.signature_path), str(unsigned)],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def _verify(self, **overrides):
        args = {"expected_root_public_key_sha256": self.root_pin,
                "expected_policy_sha256": self.policy_pin,
                "expected_generation": self.policy["generation"], "expected_sequence": self.policy["sequence"]}
        args.update(overrides)
        return verify_trust_policy(self.policy_path, self.signature_path, self.public, **args)

    def test_valid_policy_requires_all_external_pins(self):
        result = self._verify()
        self.assertTrue(result["ok"])
        self.assertEqual(result["generation"], 1)

    def test_missing_policy_digest_pin_rejected(self):
        with self.assertRaisesRegex(ValueError, "independently pinned"):
            self._verify(expected_policy_sha256=None)

    def test_policy_byte_tampering_rejected_before_signature_use(self):
        self.policy_path.write_bytes(self.policy_path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "independently pinned policy digest"):
            self._verify()

    def test_old_valid_policy_replay_rejected_by_external_digest_pin(self):
        old_digest = self.policy_pin
        self.policy["generation"] = 2
        self.policy["sequence"] = 2
        self._write_signed_policy(self.policy)
        with self.assertRaisesRegex(ValueError, "independently pinned policy digest"):
            self._verify(expected_policy_sha256=old_digest)

    def test_generation_or_sequence_rollback_rejected(self):
        with self.assertRaisesRegex(ValueError, "generation/sequence"):
            self._verify(expected_generation=2)
        with self.assertRaisesRegex(ValueError, "generation/sequence"):
            self._verify(expected_sequence=2)

    def test_wrong_trust_root_pin_rejected(self):
        with self.assertRaisesRegex(ValueError, "trust-root public-key fingerprint"):
            self._verify(expected_root_public_key_sha256="0" * 64)

    def test_signature_tampering_rejected(self):
        self.signature_path.write_bytes(self.signature_path.read_bytes() + b"x")
        with self.assertRaisesRegex(ValueError, "signature length"):
            self._verify()

    def test_duplicate_identity_or_key_rejected(self):
        self.policy["witnesses"].append({"identity": "witness-A",
                                         "public_key_sha256": "b" * 64, "status": "ACTIVE"})
        self.policy["witnesses"].sort(key=lambda item: (item["identity"], item["public_key_sha256"]))
        self._write_signed_policy(self.policy)
        self.policy_pin = _sha(self.policy_path.read_bytes())
        with self.assertRaisesRegex(ValueError, "duplicate witness"):
            self._verify()

    def test_revoked_key_remains_historically_verifiable_but_cannot_authorize_release(self):
        receipt = {"ok": True, "witness_identity": "witness-A",
                   "witness_public_key_sha256": self.witness_fp}
        active_policy = self._verify()
        self.assertTrue(authorize_new_evaluator_release(receipt, active_policy)["ok"])
        self.policy["witnesses"][0]["status"] = "REVOKED"
        self.policy["sequence"] = 2
        self._write_signed_policy(self.policy)
        self.policy_pin = _sha(self.policy_path.read_bytes())
        revoked_policy = self._verify()
        with self.assertRaisesRegex(ValueError, "revoked witness key"):
            authorize_new_evaluator_release(receipt, revoked_policy)
        # Historical receipt verification is deliberately a separate operation.
        self.assertTrue(receipt["ok"])

    def test_root_key_rotation_requires_new_out_of_band_root_pin(self):
        new_private = self.root / "rotated-root-private.pem"
        new_public = self.root / "rotated-root-public.pem"
        subprocess.run(["openssl", "genpkey", "-algorithm", "RSA",
                        "-pkeyopt", "rsa_keygen_bits:2048", "-out", str(new_private)],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        subprocess.run(["openssl", "pkey", "-in", str(new_private), "-pubout",
                        "-out", str(new_public)], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        raw = self.policy_path.read_bytes()
        unsigned = self.root / "rotated-unsigned-policy.json"
        unsigned.write_bytes(raw)
        subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(new_private),
                        "-out", str(self.signature_path), str(unsigned)],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        rotated_pin = public_key_fingerprint(new_public)
        accepted = verify_trust_policy(
            self.policy_path, self.signature_path, new_public,
            expected_root_public_key_sha256=rotated_pin,
            expected_policy_sha256=_sha(raw),
            expected_generation=1, expected_sequence=1)
        self.assertTrue(accepted["ok"])
        with self.assertRaisesRegex(ValueError, "trust-root public-key fingerprint"):
            verify_trust_policy(
                self.policy_path, self.signature_path, new_public,
                expected_root_public_key_sha256=self.root_pin,
                expected_policy_sha256=_sha(raw),
                expected_generation=1, expected_sequence=1)

    def test_witness_key_rotation_denies_old_pair_and_accepts_new_pair(self):
        old_receipt = {"ok": True, "witness_identity": "witness-A",
                       "witness_public_key_sha256": self.witness_fp}
        self.policy["sequence"] = 2
        new_fp = "b" * 64
        self.policy["witnesses"] = [{"identity": "witness-A",
                                     "public_key_sha256": new_fp, "status": "ACTIVE"}]
        self._write_signed_policy(self.policy)
        self.policy_pin = _sha(self.policy_path.read_bytes())
        rotated_policy = self._verify()
        with self.assertRaisesRegex(ValueError, "not authorized"):
            authorize_new_evaluator_release(old_receipt, rotated_policy)
        new_receipt = {"ok": True, "witness_identity": "witness-A",
                       "witness_public_key_sha256": new_fp}
        self.assertTrue(authorize_new_evaluator_release(new_receipt, rotated_policy)["ok"])

    def test_concurrent_policy_replacement_during_verification_fails_closed(self):
        from unittest.mock import patch
        import segmentation11_p1_witness_trust_policy as trust_policy
        original = trust_policy._openssl
        mutated = False

        def mutate_after_signature_verification(*args):
            nonlocal mutated
            result = original(*args)
            if len(args) >= 1 and args[0] == "dgst" and "-verify" in args and not mutated:
                mutated = True
                self.policy_path.write_bytes(self.policy_path.read_bytes() + b" ")
            return result

        with patch.object(trust_policy, "_openssl", side_effect=mutate_after_signature_verification):
            with self.assertRaisesRegex(ValueError, "changed during verification"):
                self._verify()
        self.assertTrue(mutated)

    def test_unknown_or_missing_policy_fields_rejected(self):
        self.policy["unreviewed_override"] = True
        self._write_signed_policy(self.policy)
        self.policy_pin = _sha(self.policy_path.read_bytes())
        with self.assertRaisesRegex(ValueError, "unknown top-level fields"):
            self._verify()


if __name__ == "__main__":
    unittest.main()
