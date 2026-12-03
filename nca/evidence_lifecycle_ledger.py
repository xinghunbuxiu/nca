"""Bridge NCA-2.0z lifecycle events into the existing signed evidence ledger.

Each lifecycle event is one signed ledger payload. External checkpoints remain
separate and must be retained outside the ledger/snapshot rewrite domain.
"""
from __future__ import annotations

from dataclasses import dataclass
from os import PathLike

from nca.evidence_lifecycle import EvidenceLifecycle
from nca.ledger import (
    LedgerError,
    LedgerVerification,
    append_ledger_entry,
    read_envelope_log,
    verify_ledger_with_checkpoints,
)
from nca.signatures import (
    EvidenceEnvelope,
    PublicKeyRecord,
    create_envelope,
    verify_chain,
)


@dataclass(frozen=True)
class LifecycleLedgerVerification:
    status: str
    event_count: int
    ledger_entry_count: int
    history_matches: bool
    fully_anchored: bool
    ledger_report: LedgerVerification
    reason: str


def append_lifecycle_events(
    path: str | PathLike,
    lifecycle: EvidenceLifecycle,
    private_key,
    source_id: str,
    key_id: str,
    key_registry: dict[str, PublicKeyRecord],
    as_of: str,
) -> int:
    """Append missing lifecycle events; refuse divergence or a rewritten prefix."""
    try:
        validated = EvidenceLifecycle.restore(lifecycle.snapshot())
    except (TypeError, ValueError) as exc:
        raise LedgerError("lifecycle history is invalid; refusing to sign") from exc
    events = validated.snapshot()["events"]
    existing = read_envelope_log(path)
    if existing:
        chain = verify_chain(existing, key_registry, as_of)
        if len(chain.results) != len(existing) or any(
            result.evidence_hash is None for result in chain.results
        ):
            raise LedgerError("existing lifecycle ledger signature chain is invalid")
    if len(existing) > len(events):
        raise LedgerError("signed ledger contains events absent from lifecycle history")
    for index, envelope in enumerate(existing):
        try:
            payload = envelope.payload()
        except (TypeError, ValueError) as exc:
            raise LedgerError("existing lifecycle ledger payload is invalid") from exc
        if envelope.source_id != source_id or payload != events[index]:
            raise LedgerError("lifecycle history diverges from signed ledger prefix")
    appended = 0
    for event in events[len(existing):]:
        expected_sequence = len(existing) + 1
        if event.get("sequence") != expected_sequence:
            raise LedgerError("lifecycle event sequence does not match ledger sequence")
        previous_hash = existing[-1].envelope_hash() if existing else None
        envelope = create_envelope(
            private_key, source_id, key_id, expected_sequence, as_of,
            event, previous_hash,
        )
        append_ledger_entry(path, envelope, key_registry, as_of)
        existing.append(envelope)
        appended += 1
    return appended


def verify_lifecycle_snapshot(
    snapshot: dict,
    ledger_entries: list[EvidenceEnvelope],
    checkpoints: list[EvidenceEnvelope],
    key_registry: dict[str, PublicKeyRecord],
    as_of: str,
    ledger_id: str,
) -> LifecycleLedgerVerification:
    """Check internal lifecycle validity, signed event equality, and anchor state."""
    lifecycle = EvidenceLifecycle.restore(snapshot)
    events = lifecycle.snapshot()["events"]
    report = verify_ledger_with_checkpoints(
        ledger_entries, checkpoints, key_registry, as_of, ledger_id,
    )
    matches = len(events) == len(ledger_entries)
    if matches:
        for event, envelope in zip(events, ledger_entries):
            try:
                payload = envelope.payload()
            except (TypeError, ValueError):
                matches = False
                break
            if payload != event:
                matches = False
                break
    if report.status in {
        "INVALID_LEDGER", "INVALID_CHECKPOINT_CHAIN",
        "INVALID_CHECKPOINT_AUTHORITY", "INVALID_CHECKPOINT_PAYLOAD",
        "CHECKPOINT_SCOPE_MISMATCH", "CHECKPOINT_SEQUENCE_INVALID",
        "CHECKPOINT_MISMATCH",
    }:
        return LifecycleLedgerVerification(
            report.status, len(events), len(ledger_entries), matches,
            False, report, report.reason,
        )
    if not matches:
        return LifecycleLedgerVerification(
            "EVENT_HISTORY_MISMATCH", len(events), len(ledger_entries),
            False, False, report,
            "snapshot events differ from the signed ledger event sequence",
        )
    fully_anchored = report.status == "ANCHORED"
    return LifecycleLedgerVerification(
        report.status, len(events), len(ledger_entries), True,
        fully_anchored, report,
        ("snapshot events match the signed, externally checkpointed ledger"
         if fully_anchored else
         "snapshot events match the signed ledger, but the complete history is not externally anchored"),
    )
