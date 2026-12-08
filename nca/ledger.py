"""File-backed append-only evidence ledger with signed external checkpoints.

The ledger API appends complete Ed25519 envelopes and fsyncs each line. The
checkpoint file is a separate store and must be retained/authenticated outside
the ledger's failure and rewrite domain by the operator. This module does not
provide distributed consensus, trusted time, or tamper-proof storage.
"""
from __future__ import annotations
import json, os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from nca.signatures import EvidenceEnvelope, PublicKeyRecord, create_envelope, verify_chain, verify_envelope

CHECKPOINT_TYPE = "NCA_LEDGER_CHECKPOINT_V1"
_CHECKPOINT_KEYS = {"checkpoint_type", "ledger_id", "ledger_source_id", "ledger_sequence", "ledger_head_hash"}

class LedgerError(ValueError):
    """Invalid ledger or checkpoint operation."""

@dataclass(frozen=True)
class LedgerVerification:
    status: str
    source_id: str | None
    entry_count: int
    anchored_sequence: int
    unanchored_entries: int
    checkpoint_count: int
    reason: str

def envelope_from_dict(value: dict) -> EvidenceEnvelope:
    expected = {"schema_version","source_id","key_id","sequence","issued_at","payload_json","payload_sha256","previous_hash","signature_b64"}
    if not isinstance(value, dict) or set(value) != expected:
        raise LedgerError("envelope fields do not match schema")
    try: return EvidenceEnvelope(**value)
    except TypeError as exc: raise LedgerError("malformed envelope") from exc

def read_envelope_log(path: str | os.PathLike) -> list[EvidenceEnvelope]:
    target=Path(path)
    if not target.exists(): return []
    records=[]
    with target.open("r",encoding="utf-8",newline="") as stream:
        for number,line in enumerate(stream,start=1):
            if not line.endswith("\n"): raise LedgerError(f"line {number} is incomplete (missing newline)")
            try: value=json.loads(line)
            except json.JSONDecodeError as exc: raise LedgerError(f"line {number} is not valid JSON") from exc
            records.append(envelope_from_dict(value))
    return records

def _append_fsynced(path: str | os.PathLike, envelope: EvidenceEnvelope) -> None:
    target=Path(path); target.parent.mkdir(parents=True,exist_ok=True)
    data=(json.dumps(envelope.to_dict(),ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode("utf-8")
    # Single-writer-per-file is an explicit requirement; this is not a distributed lock.
    fd=os.open(str(target),os.O_WRONLY|os.O_CREAT|os.O_APPEND,0o600)
    try:
        written=os.write(fd,data)
        if written != len(data): raise LedgerError("short append; ledger requires recovery")
        os.fsync(fd)
    finally: os.close(fd)
    try:
        dfd=os.open(str(target.parent),os.O_RDONLY)
        try: os.fsync(dfd)
        finally: os.close(dfd)
    except OSError: pass

def append_ledger_entry(path: str | os.PathLike, envelope: EvidenceEnvelope,
                        key_registry: dict[str,PublicKeyRecord], as_of: str) -> str:
    records=read_envelope_log(path)
    if records:
        chain=verify_chain(records,key_registry,as_of)
        if len(chain.results)!=len(records) or any(r.evidence_hash is None for r in chain.results):
            raise LedgerError("existing ledger chain is invalid; refusing to append")
        if envelope.source_id != records[0].source_id: raise LedgerError("one ledger file may contain only one source_id")
        seq=len(records)+1; previous=records[-1].envelope_hash()
    else: seq,previous=1,None
    result=verify_envelope(envelope,key_registry.get(envelope.key_id),as_of,seq,previous)
    if not result.trusted_now: raise LedgerError("new entry is not currently trusted: "+result.status)
    _append_fsynced(path,envelope)
    return result.evidence_hash

def create_checkpoint(private_key,authority_source_id: str,key_id: str,checkpoint_sequence: int,
                      issued_at: str,ledger_id: str,ledger_source_id: str,ledger_sequence: int,
                      ledger_head_hash: str,previous_checkpoint_hash: str|None=None) -> EvidenceEnvelope:
    if not authority_source_id or authority_source_id==ledger_source_id:
        raise ValueError("checkpoint authority must have a distinct source_id")
    if not ledger_id or ledger_sequence<1 or not ledger_head_hash:
        raise ValueError("ledger identity, positive sequence, and head hash are required")
    payload={"checkpoint_type":CHECKPOINT_TYPE,"ledger_id":ledger_id,
             "ledger_source_id":ledger_source_id,"ledger_sequence":ledger_sequence,
             "ledger_head_hash":ledger_head_hash}
    return create_envelope(private_key,authority_source_id,key_id,checkpoint_sequence,
                            issued_at,payload,previous_checkpoint_hash)

def append_checkpoint(path: str|os.PathLike,envelope: EvidenceEnvelope,
                      key_registry: dict[str,PublicKeyRecord],as_of: str) -> str:
    records=read_envelope_log(path)
    if records:
        chain=verify_chain(records,key_registry,as_of)
        if len(chain.results)!=len(records) or any(r.evidence_hash is None for r in chain.results):
            raise LedgerError("existing checkpoint chain is invalid")
        if envelope.source_id!=records[0].source_id: raise LedgerError("checkpoint log must have one authority source")
        seq=len(records)+1; previous=records[-1].envelope_hash()
    else: seq,previous=1,None
    result=verify_envelope(envelope,key_registry.get(envelope.key_id),as_of,seq,previous)
    if not result.trusted_now: raise LedgerError("checkpoint signature is not currently trusted: "+result.status)
    payload=envelope.payload()
    if not isinstance(payload,dict) or set(payload)!=_CHECKPOINT_KEYS or payload.get("checkpoint_type")!=CHECKPOINT_TYPE:
        raise LedgerError("invalid checkpoint payload")
    _append_fsynced(path,envelope)
    return result.evidence_hash

def verify_ledger_with_checkpoints(ledger_entries: Iterable[EvidenceEnvelope],
    checkpoints: Iterable[EvidenceEnvelope],key_registry: dict[str,PublicKeyRecord],
    as_of: str,ledger_id: str) -> LedgerVerification:
    entries,anchors=list(ledger_entries),list(checkpoints)
    source=entries[0].source_id if entries else None
    if not entries: return LedgerVerification("EMPTY_LEDGER",None,0,0,0,len(anchors),"ledger contains no entries")
    chain=verify_chain(entries,key_registry,as_of)
    if len(chain.results)!=len(entries) or any(r.evidence_hash is None for r in chain.results):
        return LedgerVerification("INVALID_LEDGER",source,len(entries),0,0,len(anchors),"ledger signature, sequence, or hash link failed")
    if not anchors: return LedgerVerification("NO_CHECKPOINT",source,len(entries),0,len(entries),0,"signature chain has no external checkpoint")
    cp_chain=verify_chain(anchors,key_registry,as_of)
    if len(cp_chain.results)!=len(anchors) or any(r.evidence_hash is None for r in cp_chain.results):
        return LedgerVerification("INVALID_CHECKPOINT_CHAIN",source,len(entries),0,len(entries),len(anchors),"checkpoint authority chain failed")
    authority=anchors[0].source_id
    if authority==source or any(x.source_id!=authority for x in anchors):
        return LedgerVerification("INVALID_CHECKPOINT_AUTHORITY",source,len(entries),0,len(entries),len(anchors),"checkpoint authority must be distinct and consistent")
    last=0
    for cp in anchors:
        try: p=cp.payload()
        except (ValueError,TypeError):
            return LedgerVerification("INVALID_CHECKPOINT_PAYLOAD",source,len(entries),last,len(entries)-last,len(anchors),"checkpoint payload is invalid JSON")
        if not isinstance(p,dict) or set(p)!=_CHECKPOINT_KEYS or p.get("checkpoint_type")!=CHECKPOINT_TYPE or p.get("ledger_id")!=ledger_id or p.get("ledger_source_id")!=source:
            return LedgerVerification("CHECKPOINT_SCOPE_MISMATCH",source,len(entries),last,len(entries)-last,len(anchors),"checkpoint does not identify this ledger")
        seq,head=p.get("ledger_sequence"),p.get("ledger_head_hash")
        if not isinstance(seq,int) or isinstance(seq,bool) or seq<=last or not isinstance(head,str):
            return LedgerVerification("CHECKPOINT_SEQUENCE_INVALID",source,len(entries),last,len(entries)-last,len(anchors),"checkpoint sequence is invalid or not increasing")
        if seq > len(entries):
            return LedgerVerification("CHECKPOINT_MISMATCH",source,len(entries),last,len(entries)-last,len(anchors),"ledger is truncated before a previously checkpointed sequence")
        if entries[seq-1].envelope_hash()!=head:
            return LedgerVerification("CHECKPOINT_MISMATCH",source,len(entries),last,len(entries)-last,len(anchors),"ledger prefix differs from signed checkpoint")
        last=seq
    tail=len(entries)-last
    return LedgerVerification("ANCHORED" if tail==0 else "UNANCHORED_TAIL",source,len(entries),last,tail,len(anchors),
        "latest ledger entry matches checkpoint" if tail==0 else "prefix is checkpointed; later entries are not externally anchored")
