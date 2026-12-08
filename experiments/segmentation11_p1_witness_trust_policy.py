#!/usr/bin/env python3
"""Externally anchored, signed witness trust policy for SEG-11 P1.

The caller must obtain BOTH expected pins and the expected policy generation/
sequence from an authenticated channel independent of the policy files.
"""
from __future__ import annotations
import hashlib
import json
import re
import stat
import subprocess
import tempfile
from pathlib import Path

SCHEMA = "NCA-SEG11-P1-WITNESS-TRUST-POLICY-01"
_HEX = re.compile(r"^[0-9a-f]{64}$")


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _openssl(*args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["openssl", *args], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except FileNotFoundError as exc:
        raise RuntimeError("OpenSSL CLI is required") from exc
    except subprocess.CalledProcessError as exc:
        raise ValueError("trust-policy OpenSSL operation failed: " +
                         exc.stderr.decode("utf-8", "replace").strip()) from exc


def public_key_fingerprint(public_key: Path) -> str:
    if public_key.is_symlink() or not public_key.is_file():
        raise ValueError("trust-root public key must be a regular non-symlink file")
    with tempfile.TemporaryDirectory() as td:
        der = Path(td) / "root.der"
        _openssl("pkey", "-pubin", "-in", str(public_key),
                 "-outform", "DER", "-out", str(der))
        return _sha(der.read_bytes())


def _rsa_signature_length(public_key: Path) -> int:
    output = _openssl("rsa", "-pubin", "-in", str(public_key),
                       "-modulus", "-noout").stdout.decode("ascii", "strict")
    match = re.fullmatch(r"Modulus=([0-9A-Fa-f]+)\s*", output)
    if not match:
        raise ValueError("trust root must be an RSA public key")
    modulus = match.group(1)
    return (len(modulus) + 1) // 2


def _read_regular(path: Path, label: str) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError(label + " must be a regular non-symlink file")
    return path.read_bytes()


def verify_trust_policy(policy_path: Path, signature_path: Path,
                        root_public_key: Path, *,
                        expected_root_public_key_sha256: str,
                        expected_policy_sha256: str,
                        expected_generation: int,
                        expected_sequence: int) -> dict:
    """Verify exact policy bytes, pinned root, signature and externally pinned version."""
    for name, value in (("trust-root fingerprint", expected_root_public_key_sha256),
                        ("policy digest", expected_policy_sha256)):
        if not isinstance(value, str) or not _HEX.fullmatch(value):
            raise ValueError("an independently pinned lowercase SHA-256 " + name + " is required")
    if type(expected_generation) is not int or expected_generation < 1:
        raise ValueError("expected policy generation must be a positive integer")
    if type(expected_sequence) is not int or expected_sequence < 1:
        raise ValueError("expected policy sequence must be a positive integer")

    raw = _read_regular(policy_path, "trust policy")
    signature = _read_regular(signature_path, "trust policy signature")
    actual_policy_digest = _sha(raw)
    if actual_policy_digest != expected_policy_sha256:
        raise ValueError("trust policy digest does not match the independently pinned policy digest")

    root_fingerprint = public_key_fingerprint(root_public_key)
    if root_fingerprint != expected_root_public_key_sha256:
        raise ValueError("trust-root public-key fingerprint does not match the independent pin")
    if len(signature) != _rsa_signature_length(root_public_key):
        raise ValueError("trust-policy signature length does not match RSA root modulus")

    with tempfile.TemporaryDirectory() as td:
        policy_file = Path(td) / "policy.json"
        signature_file = Path(td) / "policy.sig"
        policy_file.write_bytes(raw)
        signature_file.write_bytes(signature)
        _openssl("dgst", "-sha256", "-verify", str(root_public_key),
                 "-signature", str(signature_file), str(policy_file))

    try:
        policy = json.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("trust policy is not valid UTF-8 JSON") from exc
    if not isinstance(policy, dict) or raw != _canonical(policy) + b"\n":
        raise ValueError("trust policy must use canonical JSON encoding with one trailing newline")
    if set(policy) != {"schema", "generation", "sequence", "witnesses"}:
        raise ValueError("trust policy has missing or unknown top-level fields")
    if policy["schema"] != SCHEMA:
        raise ValueError("unsupported witness trust-policy schema")
    if policy["generation"] != expected_generation or policy["sequence"] != expected_sequence:
        raise ValueError("trust policy generation/sequence does not match independently pinned version")
    if type(policy["generation"]) is not int or type(policy["sequence"]) is not int:
        raise ValueError("trust policy generation and sequence must be integers")
    witnesses = policy["witnesses"]
    if not isinstance(witnesses, list):
        raise ValueError("trust policy witnesses must be a list")

    identities, fingerprints = set(), set()
    normalized = []
    for entry in witnesses:
        if not isinstance(entry, dict) or set(entry) != {"identity", "public_key_sha256", "status"}:
            raise ValueError("each witness entry must contain exactly identity, public_key_sha256, status")
        identity, fingerprint, status = entry["identity"], entry["public_key_sha256"], entry["status"]
        if not isinstance(identity, str) or not identity or identity.strip() != identity:
            raise ValueError("witness identity must be a non-empty trimmed string")
        if not isinstance(fingerprint, str) or not _HEX.fullmatch(fingerprint):
            raise ValueError("witness public-key fingerprint must be lowercase SHA-256")
        if status not in ("ACTIVE", "REVOKED"):
            raise ValueError("witness status must be ACTIVE or REVOKED")
        if identity in identities or fingerprint in fingerprints:
            raise ValueError("duplicate witness identity or public-key fingerprint")
        identities.add(identity); fingerprints.add(fingerprint)
        normalized.append({"identity": identity, "public_key_sha256": fingerprint, "status": status})
    if normalized != sorted(normalized, key=lambda item: (item["identity"], item["public_key_sha256"])):
        raise ValueError("witness entries must be sorted by identity and fingerprint")

    # Detect a policy/signature/root file replacement racing this verification.
    # This narrows local TOCTOU exposure; it is not an atomic filesystem snapshot
    # or a substitute for an authenticated monotonic policy service.
    if _read_regular(policy_path, "trust policy") != raw:
        raise ValueError("trust policy changed during verification")
    if _read_regular(signature_path, "trust policy signature") != signature:
        raise ValueError("trust-policy signature changed during verification")
    if public_key_fingerprint(root_public_key) != root_fingerprint:
        raise ValueError("trust-root public key changed during verification")

    return {"ok": True, "policy": policy, "policy_sha256": actual_policy_digest,
            "trust_root_public_key_sha256": root_fingerprint,
            "generation": policy["generation"], "sequence": policy["sequence"]}


def authorize_new_evaluator_release(verified_receipt: dict, verified_policy: dict) -> dict:
    """Authorize only a currently ACTIVE signed-receipt identity/key pair.

    This does not alter historical signature verification: revoked keys may still
    verify old receipts, but cannot authorize a new evaluator release.
    """
    if not isinstance(verified_receipt, dict) or verified_receipt.get("ok") is not True:
        raise ValueError("a cryptographically verified witness receipt is required")
    if not isinstance(verified_policy, dict) or verified_policy.get("ok") is not True:
        raise ValueError("an independently pinned and verified trust policy is required")
    identity = verified_receipt.get("witness_identity")
    fingerprint = verified_receipt.get("witness_public_key_sha256")
    matches = [entry for entry in verified_policy["policy"]["witnesses"]
               if entry["identity"] == identity and entry["public_key_sha256"] == fingerprint]
    if len(matches) != 1:
        raise ValueError("witness identity and public-key fingerprint are not authorized by trust policy")
    if matches[0]["status"] != "ACTIVE":
        raise ValueError("revoked witness key cannot authorize a new evaluator release")
    return {"ok": True, "witness_identity": identity,
            "witness_public_key_sha256": fingerprint,
            "policy_sha256": verified_policy["policy_sha256"],
            "generation": verified_policy["generation"],
            "sequence": verified_policy["sequence"],
            "authorization": "ACTIVE_WITNESS_TRUST_POLICY_MATCH"}
