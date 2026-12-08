"""Evaluator-only verifier-initiated acquisition challenge model.

This module models freshness, response binding, durable challenge consumption,
and commit-before-reveal. It does not prove physical observation, actor
independence, upstream independence, or error independence.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
import hashlib
import hmac
import json
from typing import Any


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


@dataclass(frozen=True)
class Challenge:
    challenge_id: str
    nonce: str
    claim_id: str
    scope: str
    issued_at: str
    expires_at: str
    verifier_key_id: str
    mac: str

    def unsigned(self) -> dict:
        return {key: value for key, value in asdict(self).items() if key != "mac"}


@dataclass(frozen=True)
class Response:
    challenge_id: str
    nonce: str
    claim_id: str
    scope: str
    collector_id: str
    key_id: str
    response_id: str
    sequence: int
    observed_at: str
    payload: dict
    payload_sha256: str
    upstream_ref: str | None
    transformation_log: tuple[str, ...]
    parent_evidence_ids: tuple[str, ...]
    mac: str

    def unsigned(self) -> dict:
        data = asdict(self)
        data.pop("mac")
        data["transformation_log"] = list(self.transformation_log)
        data["parent_evidence_ids"] = list(self.parent_evidence_ids)
        return data


@dataclass(frozen=True)
class Commitment:
    collector_id: str
    response_digest: str
    salt: str
    mac: str


def issue_challenge(*, challenge_id: str, nonce: str, claim_id: str, scope: str,
                    issued_at: str, expires_at: str, verifier_key_id: str,
                    verifier_secret: bytes) -> Challenge:
    date.fromisoformat(issued_at)
    date.fromisoformat(expires_at)
    if expires_at < issued_at:
        raise ValueError("challenge expiry precedes issue date")
    if not all(isinstance(x, str) and x.strip() for x in
               (challenge_id, nonce, claim_id, scope, verifier_key_id)):
        raise ValueError("challenge identifiers, nonce, claim and scope are required")
    unsigned = {
        "challenge_id": challenge_id, "nonce": nonce, "claim_id": claim_id,
        "scope": scope, "issued_at": issued_at, "expires_at": expires_at,
        "verifier_key_id": verifier_key_id,
    }
    mac = hmac.new(verifier_secret, canonical(unsigned), hashlib.sha256).hexdigest()
    return Challenge(**unsigned, mac=mac)


def create_response(challenge: Challenge, *, collector_id: str, key_id: str,
                    response_id: str, sequence: int, observed_at: str,
                    payload: dict, upstream_ref: str | None,
                    transformation_log: tuple[str, ...] = (),
                    parent_evidence_ids: tuple[str, ...] = (),
                    collector_secret: bytes) -> Response:
    date.fromisoformat(observed_at)
    if sequence < 1:
        raise ValueError("sequence must be >= 1")
    payload_hash = hashlib.sha256(canonical(payload)).hexdigest()
    unsigned = {
        "challenge_id": challenge.challenge_id, "nonce": challenge.nonce,
        "claim_id": challenge.claim_id, "scope": challenge.scope,
        "collector_id": collector_id, "key_id": key_id,
        "response_id": response_id, "sequence": sequence,
        "observed_at": observed_at, "payload": payload,
        "payload_sha256": payload_hash, "upstream_ref": upstream_ref,
        "transformation_log": list(transformation_log),
        "parent_evidence_ids": list(parent_evidence_ids),
    }
    mac = hmac.new(collector_secret, canonical(unsigned), hashlib.sha256).hexdigest()
    return Response(**{**unsigned, "transformation_log": tuple(transformation_log),
                       "parent_evidence_ids": tuple(parent_evidence_ids), "mac": mac})


class ChallengeVerifier:
    """In-memory reference model of a durable challenge-consumption registry.

    A production implementation would need transactional durable storage and
    rollback protection; this evaluator models the state transition only.
    """
    def __init__(self, verifier_secret: bytes, verifier_key_id: str,
                 collector_keys: dict[str, tuple[str, bytes]]) -> None:
        self.verifier_secret = verifier_secret
        self.verifier_key_id = verifier_key_id
        self.collector_keys = dict(collector_keys)
        self.consumed_challenges: set[str] = set()
        self.consumed_nonces: set[str] = set()

    def verify(self, challenge: Challenge, response: Response, as_of: str) -> dict:
        date.fromisoformat(as_of)
        expected_challenge_mac = hmac.new(
            self.verifier_secret, canonical(challenge.unsigned()), hashlib.sha256
        ).hexdigest()
        if challenge.verifier_key_id != self.verifier_key_id or not hmac.compare_digest(
            expected_challenge_mac, challenge.mac
        ):
            return self._result("INVALID_CHALLENGE", "challenge signature or verifier key invalid")
        if as_of < challenge.issued_at or as_of > challenge.expires_at:
            return self._result("CHALLENGE_EXPIRED", "challenge is outside its validity window")
        if challenge.challenge_id in self.consumed_challenges or challenge.nonce in self.consumed_nonces:
            return self._result("REPLAY_DETECTED", "challenge ID or nonce was already consumed")
        if (response.challenge_id != challenge.challenge_id
                or response.nonce != challenge.nonce
                or response.claim_id != challenge.claim_id
                or response.scope != challenge.scope):
            return self._result("CHALLENGE_BINDING_MISMATCH", "response is not bound to this challenge")
        if response.sequence < 1:
            return self._result("INVALID_SEQUENCE", "response sequence must be positive")
        if hashlib.sha256(canonical(response.payload)).hexdigest() != response.payload_sha256:
            return self._result("PAYLOAD_HASH_MISMATCH", "payload digest does not match canonical payload")
        registered = self.collector_keys.get(response.key_id)
        if registered is None or registered[0] != response.collector_id:
            return self._result("UNKNOWN_COLLECTOR_KEY", "collector key is not enrolled for this source")
        expected_response_mac = hmac.new(
            registered[1], canonical(response.unsigned()), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected_response_mac, response.mac):
            return self._result("INVALID_RESPONSE_SIGNATURE", "response authentication failed")
        self.consumed_challenges.add(challenge.challenge_id)
        self.consumed_nonces.add(challenge.nonce)
        return self._result("VALID_FRESH_BOUND_RESPONSE",
                            "fresh challenge and response binding validated; acquisition independence remains unproven")

    @staticmethod
    def _result(status: str, reason: str) -> dict:
        return {
            "status": status,
            "freshness_validated": status == "VALID_FRESH_BOUND_RESPONSE",
            "response_binding_validated": status == "VALID_FRESH_BOUND_RESPONSE",
            "acquisition_independence_proven": False,
            "error_independence_proven": False,
            "reason": reason,
        }


def make_commitment(response: Response, salt: str, collector_secret: bytes) -> Commitment:
    response_digest = digest(response.unsigned())
    body = {"collector_id": response.collector_id, "response_digest": response_digest, "salt": salt}
    mac = hmac.new(collector_secret, canonical(body), hashlib.sha256).hexdigest()
    return Commitment(response.collector_id, response_digest, salt, mac)


def verify_reveal(commitment: Commitment, response: Response, collector_secret: bytes) -> bool:
    body = {"collector_id": commitment.collector_id,
            "response_digest": commitment.response_digest, "salt": commitment.salt}
    expected = hmac.new(collector_secret, canonical(body), hashlib.sha256).hexdigest()
    return (
        commitment.collector_id == response.collector_id
        and hmac.compare_digest(expected, commitment.mac)
        and hmac.compare_digest(commitment.response_digest, digest(response.unsigned()))
    )
