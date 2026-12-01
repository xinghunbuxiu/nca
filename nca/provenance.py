"""Tamper-evident evidence envelopes with source-key lifecycle checks.

This first implementation uses HMAC-SHA256 (a symmetric message-authentication
code), not a public-key digital signature. It is deliberately dependency-free.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
import hashlib
import hmac
import json
from typing import Any

def _day(value: str) -> date:
    try:
        parsed=date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("dates must use ISO YYYY-MM-DD") from exc
    if parsed.isoformat()!=value:
        raise ValueError("dates must use canonical ISO YYYY-MM-DD")
    return parsed

def _canonical(value: Any) -> str:
    try:
        return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
    except (TypeError,ValueError) as exc:
        raise ValueError("payload must be finite JSON-compatible data") from exc

@dataclass(frozen=True)
class SourceKey:
    source_id: str
    key_id: str
    secret: bytes = field(repr=False)
    active_from: str = "1970-01-01"
    revoked_at: str | None = None
    compromised_from: str | None = None

    def __post_init__(self):
        if not self.source_id.strip() or not self.key_id.strip():
            raise ValueError("source_id and key_id must be non-empty")
        if not isinstance(self.secret,bytes) or len(self.secret)<32:
            raise ValueError("HMAC secret must contain at least 32 bytes")
        _day(self.active_from)
        if self.revoked_at is not None:
            _day(self.revoked_at)
            if self.revoked_at < self.active_from:
                raise ValueError("revoked_at cannot precede active_from")
        if self.compromised_from is not None:
            _day(self.compromised_from)
            if self.compromised_from < self.active_from:
                raise ValueError("compromised_from cannot precede active_from")

@dataclass(frozen=True)
class EvidenceEnvelope:
    source_id: str
    key_id: str
    sequence: int
    issued_at: str
    payload_json: str
    payload_sha256: str
    previous_hash: str | None
    mac_sha256: str

    def payload(self) -> Any:
        return json.loads(self.payload_json)

    def unsigned_dict(self) -> dict[str,Any]:
        return {"source_id":self.source_id,"key_id":self.key_id,"sequence":self.sequence,
                "issued_at":self.issued_at,"payload_json":self.payload_json,
                "payload_sha256":self.payload_sha256,"previous_hash":self.previous_hash}

    def to_dict(self) -> dict[str,Any]:
        return {**self.unsigned_dict(),"mac_sha256":self.mac_sha256}

    def envelope_hash(self) -> str:
        return hashlib.sha256(_canonical(self.to_dict()).encode("utf-8")).hexdigest()

@dataclass(frozen=True)
class Verification:
    status: str
    trusted_now: bool
    evidence_hash: str | None
    reason: str

def create_envelope(source_key: SourceKey, sequence: int, issued_at: str,
                    payload: Any, previous_hash: str | None = None) -> EvidenceEnvelope:
    issued=_day(issued_at)
    if sequence<1:
        raise ValueError("sequence must be >= 1")
    if sequence==1 and previous_hash is not None:
        raise ValueError("first envelope cannot have a previous_hash")
    if sequence>1 and (not isinstance(previous_hash,str) or len(previous_hash)!=64):
        raise ValueError("subsequent envelopes require a SHA-256 previous_hash")
    if issued < _day(source_key.active_from):
        raise ValueError("key was not active when evidence was issued")
    if source_key.revoked_at and issued >= _day(source_key.revoked_at):
        raise ValueError("cannot issue evidence on or after key revocation")
    if source_key.compromised_from and issued >= _day(source_key.compromised_from):
        raise ValueError("cannot issue evidence on or after known compromise")
    payload_json=_canonical(payload)
    payload_hash=hashlib.sha256(payload_json.encode("utf-8")).hexdigest()
    unsigned={"source_id":source_key.source_id,"key_id":source_key.key_id,
        "sequence":sequence,"issued_at":issued_at,"payload_json":payload_json,
        "payload_sha256":payload_hash,"previous_hash":previous_hash}
    mac=hmac.new(source_key.secret,_canonical(unsigned).encode("utf-8"),hashlib.sha256).hexdigest()
    return EvidenceEnvelope(**unsigned,mac_sha256=mac)

def verify_envelope(envelope: EvidenceEnvelope, source_key: SourceKey | None,
                    as_of: str, expected_sequence: int = 1,
                    expected_previous_hash: str | None = None) -> Verification:
    now=_day(as_of)
    try:
        issued=_day(envelope.issued_at)
        payload_hash=hashlib.sha256(envelope.payload_json.encode("utf-8")).hexdigest()
        parsed=json.loads(envelope.payload_json)
        if _canonical(parsed)!=envelope.payload_json or payload_hash!=envelope.payload_sha256:
            return Verification("INVALID_PAYLOAD",False,None,"payload is not canonical or its digest differs")
    except (ValueError,TypeError,json.JSONDecodeError):
        return Verification("INVALID_PAYLOAD",False,None,"payload cannot be validated")
    if issued>now:
        return Verification("FUTURE_EVIDENCE",False,None,"evidence timestamp is later than verification date")
    if envelope.sequence!=expected_sequence or envelope.previous_hash!=expected_previous_hash:
        return Verification("INVALID_CHAIN",False,None,"sequence or previous-envelope hash does not match")
    if source_key is None:
        return Verification("UNKNOWN_KEY",False,None,"source key is not present in the trusted key registry")
    if envelope.source_id!=source_key.source_id or envelope.key_id!=source_key.key_id:
        return Verification("KEY_IDENTITY_MISMATCH",False,None,"envelope source/key identity does not match registry")
    if issued<_day(source_key.active_from):
        return Verification("KEY_NOT_YET_ACTIVE",False,None,"key was not active at evidence issue time")
    expected=hmac.new(source_key.secret,_canonical(envelope.unsigned_dict()).encode("utf-8"),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,envelope.mac_sha256):
        return Verification("INVALID_MAC",False,None,"message authentication code does not match")
    if source_key.compromised_from and issued>=_day(source_key.compromised_from):
        return Verification("KEY_COMPROMISED",False,None,"evidence was issued on or after the known compromise date")
    if source_key.revoked_at and issued>=_day(source_key.revoked_at):
        return Verification("KEY_REVOKED",False,None,"evidence was issued on or after key revocation")
    evidence_hash=envelope.envelope_hash()
    if source_key.compromised_from and now>=_day(source_key.compromised_from):
        return Verification("VALID_PRE_COMPROMISE",False,evidence_hash,
            "MAC and chain are valid, but current trust is withheld after key compromise")
    if source_key.revoked_at and now>=_day(source_key.revoked_at):
        return Verification("VALID_PRE_REVOCATION",False,evidence_hash,
            "MAC and chain are valid historically, but the key is no longer currently trusted")
    return Verification("VALID",True,evidence_hash,"MAC, payload digest, key identity, and chain position verified")

def verify_chain(envelopes: list[EvidenceEnvelope], keys: dict[str,SourceKey],
                 as_of: str) -> list[Verification]:
    results=[]
    previous=None
    for index,envelope in enumerate(envelopes,1):
        key=keys.get(envelope.key_id)
        result=verify_envelope(envelope,key,as_of,index,previous)
        results.append(result)
        if result.evidence_hash is None:
            break
        previous=result.evidence_hash
    return results
