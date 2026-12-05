"""SEGMENTATION-10 append-only independent-adjudication evidence ledger.

Answers are evidence events, not automatically trusted gold labels. This module
binds responses to a committed blind inquiry manifest and preserves conflicts.
It never updates source calibration.
"""
from __future__ import annotations
import hashlib
import json
from collections import defaultdict
from typing import Mapping, Sequence

GENESIS = "0" * 64
ANSWERS = {"UNIT", "NOT_UNIT", "UNSURE"}


def _canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def prepare_inquiry_manifest(policy_result: Mapping) -> dict:
    if not isinstance(policy_result, Mapping) or policy_result.get("schema_version") != 1:
        raise ValueError("invalid SEGMENTATION-09 policy result")
    packets = policy_result.get("adjudicator_packets")
    if not isinstance(packets, list):
        raise ValueError("adjudicator_packets must be a list")
    inquiries = []
    seen = set()
    for packet in packets:
        if not isinstance(packet, Mapping) or set(packet) != {
            "inquiry_id", "target_id", "raw_text", "question", "source_responses_hidden"
        }:
            raise ValueError("invalid blind adjudicator packet")
        if packet["source_responses_hidden"] is not True:
            raise ValueError("source responses must remain hidden")
        if not all(isinstance(packet[k], str) and packet[k]
                   for k in ("inquiry_id", "target_id", "raw_text", "question")):
            raise ValueError("inquiry fields must be non-empty strings")
        if packet["inquiry_id"] in seen:
            raise ValueError("duplicate inquiry ID")
        seen.add(packet["inquiry_id"])
        inquiries.append({
            "inquiry_id": packet["inquiry_id"],
            "target_id": packet["target_id"],
            "raw_text_digest": hashlib.sha256(packet["raw_text"].encode("utf-8")).hexdigest(),
            "question": packet["question"],
        })
    body = {"schema_version": 1, "inquiries": inquiries}
    return {**body, "inquiry_manifest_digest": _digest(body)}


def _validate_manifest(manifest: Mapping) -> dict:
    if not isinstance(manifest, Mapping) or set(manifest) != {
        "schema_version", "inquiries", "inquiry_manifest_digest"
    } or manifest["schema_version"] != 1 or not isinstance(manifest["inquiries"], list):
        raise ValueError("invalid inquiry manifest")
    body = {"schema_version": 1, "inquiries": manifest["inquiries"]}
    if _digest(body) != manifest["inquiry_manifest_digest"]:
        raise ValueError("inquiry manifest digest mismatch")
    by_id = {}
    for item in manifest["inquiries"]:
        if not isinstance(item, Mapping) or set(item) != {
            "inquiry_id", "target_id", "raw_text_digest", "question"
        }:
            raise ValueError("invalid inquiry manifest item")
        if item["inquiry_id"] in by_id:
            raise ValueError("duplicate inquiry manifest ID")
        by_id[item["inquiry_id"]] = item
    return by_id


def _event_hash(event_without_hash: Mapping) -> str:
    return _digest(event_without_hash)


def validate_ledger(manifest: Mapping, events: Sequence[Mapping]) -> None:
    inquiries = _validate_manifest(manifest)
    previous = GENESIS
    seen_event_ids = set()
    seen_adjudicators = set()
    for index, event in enumerate(events, start=1):
        required = {
            "sequence", "event_id", "inquiry_id", "target_id", "inquiry_manifest_digest",
            "adjudicator_id", "answer", "previous_hash", "event_hash",
        }
        if not isinstance(event, Mapping) or set(event) != required:
            raise ValueError("invalid adjudication event schema")
        if event["sequence"] != index or event["previous_hash"] != previous:
            raise ValueError("adjudication ledger sequence/hash-chain mismatch")
        if event["event_id"] in seen_event_ids or not event["event_id"]:
            raise ValueError("duplicate or empty event ID")
        if (event["inquiry_id"], event["adjudicator_id"]) in seen_adjudicators:
            raise ValueError("adjudicator already answered this inquiry")
        inquiry = inquiries.get(event["inquiry_id"])
        if inquiry is None or inquiry["target_id"] != event["target_id"]:
            raise ValueError("event does not match committed inquiry")
        if event["inquiry_manifest_digest"] != manifest["inquiry_manifest_digest"]:
            raise ValueError("event inquiry digest mismatch")
        if not isinstance(event["adjudicator_id"], str) or not event["adjudicator_id"]:
            raise ValueError("invalid adjudicator ID")
        if event["answer"] not in ANSWERS:
            raise ValueError("invalid adjudication answer")
        body = {k: event[k] for k in required if k != "event_hash"}
        expected_hash = _event_hash(body)
        if event["event_hash"] != expected_hash:
            raise ValueError("adjudication event hash mismatch")
        seen_event_ids.add(event["event_id"])
        seen_adjudicators.add((event["inquiry_id"], event["adjudicator_id"]))
        previous = event["event_hash"]


def append_adjudication(
    manifest: Mapping,
    events: Sequence[Mapping],
    *,
    inquiry_id: str,
    adjudicator_id: str,
    answer: str,
    event_id: str,
) -> list[dict]:
    validate_ledger(manifest, events)
    inquiries = _validate_manifest(manifest)
    if inquiry_id not in inquiries:
        raise ValueError("unknown inquiry ID")
    if not isinstance(adjudicator_id, str) or not adjudicator_id:
        raise ValueError("adjudicator_id must be non-empty")
    if answer not in ANSWERS:
        raise ValueError("answer must be UNIT, NOT_UNIT, or UNSURE")
    if not isinstance(event_id, str) or not event_id:
        raise ValueError("event_id must be non-empty")
    if any(e["event_id"] == event_id for e in events):
        raise ValueError("duplicate event ID")
    if any(e["inquiry_id"] == inquiry_id and e["adjudicator_id"] == adjudicator_id for e in events):
        raise ValueError("adjudicator already answered this inquiry")
    previous = events[-1]["event_hash"] if events else GENESIS
    item = inquiries[inquiry_id]
    body = {
        "sequence": len(events) + 1,
        "event_id": event_id,
        "inquiry_id": inquiry_id,
        "target_id": item["target_id"],
        "inquiry_manifest_digest": manifest["inquiry_manifest_digest"],
        "adjudicator_id": adjudicator_id,
        "answer": answer,
        "previous_hash": previous,
    }
    event = {**body, "event_hash": _event_hash(body)}
    updated = [dict(e) for e in events] + [event]
    validate_ledger(manifest, updated)
    return updated


def summarize_adjudications(manifest: Mapping, events: Sequence[Mapping]) -> dict:
    inquiries = _validate_manifest(manifest)
    validate_ledger(manifest, events)
    grouped = defaultdict(list)
    for event in events:
        grouped[event["inquiry_id"]].append(event["answer"])
    result = {}
    for inquiry_id, item in inquiries.items():
        answers = grouped[inquiry_id]
        decisive = {a for a in answers if a != "UNSURE"}
        if not answers or not decisive:
            status = "UNKNOWN"
        elif len(decisive) > 1:
            status = "CONFLICT"
        elif "UNSURE" in answers:
            status = "PARTIAL_UNCERTAINTY"
        elif len(answers) == 1:
            status = "SINGLE_ADJUDICATION_NOT_VERIFIED_GOLD"
        else:
            status = "MULTI_ADJUDICATOR_AGREEMENT_NOT_PROOF_OF_TRUTH"
        result[inquiry_id] = {
            "target_id": item["target_id"],
            "answers": list(answers),
            "adjudicator_count": len(answers),
            "status": status,
            "eligible_as_trusted_gold": False,
            "calibration_update_performed": False,
        }
    return {
        "schema_version": 1,
        "inquiry_manifest_digest": manifest["inquiry_manifest_digest"],
        "inquiries": result,
        "source_calibration_updated": False,
        "adjudicator_agreement_is_truth": False,
    }
