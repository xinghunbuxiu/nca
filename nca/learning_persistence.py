"""Portable persistence bridge for bounded NCA learning-cycle state.

The bridge stores raw observations and per-candidate revision histories as
validated KnowledgeArchive records, then appends a digest-linked event to the
single-writer learning ledger. Archive writes and ledger append are NOT one
distributed transaction; operation IDs make ledger retries idempotent.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Iterable

from nca.candidate_revision import CandidateRevisionLedger
from nca.cognition import Observation
from nca.knowledge_archive import KnowledgeArchive
from nca.knowledge_records import seal_record
from nca.learning_event_ledger import AppendOnlyLearningLedger

_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")


class LearningPersistenceError(ValueError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _ref(record: dict) -> dict:
    return {"record_id": record["record_id"], "record_type": record["record_type"],
            "digest": record["content_digest"]}


def _record(*, record_id: str, record_type: str, payload: dict,
            origin_node: str, parents: list[dict] | None = None,
            source_refs: list[dict] | None = None) -> dict:
    row = {
        "schema": "NCA-KNOWLEDGE-RECORD",
        "schema_version": "1.0.0",
        "record_id": record_id,
        "record_type": record_type,
        "created_at": _now(),
        "origin_node": origin_node,
        "producer": {"name": "nca-learning-persistence", "version": "0.1.0"},
        "provenance": {"method": "learning_cycle_persistence_v0.1",
                       "parents": parents or [], "source_refs": source_refs or []},
        "access": {"classification": "PRIVATE"},
        "retention": {"class": "LONG_TERM"},
        "lifecycle": {"state": "UNDER_REVIEW"},
        "content_digest": "sha256:" + "0" * 64,
        "payload": payload,
    }
    return seal_record(row)


def persist_learning_cycle(*, session_id: str, training_observations: Iterable[Observation],
                           candidate_ledger: CandidateRevisionLedger, report,
                           archive: KnowledgeArchive,
                           event_ledger: AppendOnlyLearningLedger,
                           origin_node: str = "worker:nca-learning") -> dict:
    """Persist observations, candidate revisions, and a ledger-linked event."""
    if not isinstance(session_id, str) or not _SAFE_ID.fullmatch(session_id):
        raise LearningPersistenceError("session_id must be a safe record identifier")
    if not isinstance(origin_node, str) or not _SAFE_ID.fullmatch(origin_node):
        raise LearningPersistenceError("origin_node must be a safe record identifier")
    if not isinstance(candidate_ledger, CandidateRevisionLedger):
        raise LearningPersistenceError("candidate_ledger must be CandidateRevisionLedger")
    observations = tuple(training_observations)
    if not observations:
        raise LearningPersistenceError("training_observations must not be empty")
    for item in observations:
        if not isinstance(item, Observation):
            raise LearningPersistenceError("every training item must be an Observation")
        item.validate()

    snapshot = candidate_ledger.snapshot()
    observation_payload = {
        "schema_version": 1,
        "observations": [
            {"observation_id": item.observation_id, "content": item.content,
             "source_id": item.source_id, "modality": item.modality,
             "content_sha256": item.content_sha256}
            for item in observations
        ],
        "report": {
            "task_id": report.task_id,
            "scope": report.scope,
            "hypothesis_language": report.hypothesis_language,
            "execution_provider": report.execution_provider,
            "raw_observation_ids": list(report.raw_observation_ids),
            "executed_test_ids": list(report.executed_test_ids),
            "limitations": list(report.limitations),
        },
    }
    raw_bytes = json.dumps(observation_payload, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"), allow_nan=False).encode("utf-8")
    snapshot_bytes = json.dumps(snapshot, ensure_ascii=False, sort_keys=True,
                                separators=(",", ":"), allow_nan=False).encode("utf-8")
    candidate_snapshot_digest = "sha256:" + hashlib.sha256(snapshot_bytes).hexdigest()
    operation_id = f"learning-cycle:{session_id}"
    existing = next((item for item in event_ledger.read_events()
                     if item["operation_id"] == operation_id), None)
    source_object_digest = "sha256:" + hashlib.sha256(raw_bytes).hexdigest()
    if existing is not None:
        prior = existing["payload"]
        if (prior.get("session_id") != session_id
                or prior.get("source_object_digest") != source_object_digest
                or prior.get("candidate_snapshot_digest") != candidate_snapshot_digest):
            raise LearningPersistenceError("session_id already exists with different learning content")
        source_blob = prior["source_record_blob_digest"]
        candidate_blobs = prior["candidate_record_blob_digests"]
        event_blob = prior["learning_event_record_blob_digest"]
        return {
            "session_id": session_id,
            "source_object_digest": source_object_digest,
            "source_record": archive.get_record(source_blob),
            "source_record_blob_digest": source_blob,
            "candidate_records": [archive.get_record(item) for item in candidate_blobs],
            "candidate_record_blob_digests": candidate_blobs,
            "learning_event_record": archive.get_record(event_blob),
            "learning_event_record_blob_digest": event_blob,
            "ledger_event": existing,
            "idempotent_replay": True,
        }

    archive.put_object(raw_bytes)
    source_record = _record(
        record_id=f"source:{session_id}", record_type="source",
        origin_node=origin_node,
        payload={"media_type": "application/vnd.nca.learning-cycle+json",
                 "byte_length": len(raw_bytes), "object_digest": source_object_digest,
                 "acquisition_method": "learning_cycle_observation_snapshot",
                 "title": f"Learning cycle {session_id}"},
    )
    source_blob_digest = archive.put_record(source_record)
    source_ref = _ref(source_record)

    claim_records, claim_blobs = [], []
    revisions_by_candidate = {}
    for candidate in snapshot["candidates"]:
        cid = candidate["candidate_id"]
        history = [entry for entry in candidate_ledger.history(cid)]
        event_rows = [
            {"sequence": index, "event": event}
            for index, event in enumerate(snapshot["events"])
            if event["candidate_id"] == cid
        ]
        current = candidate_ledger.current(cid)
        payload = {
            "proposition": f"Candidate rule {cid}",
            "claim_kind": "HYPOTHESIS",
            "scope": candidate["scope"],
            "qualifiers": {
                "candidate_spec": candidate,
                "revision_history": [
                    {"revision_id": item.revision_id, "version": item.version,
                     "previous_revision_id": item.previous_revision_id,
                     "event_id": item.event_id, "relation": item.relation,
                     "status": item.status, "support_count": item.support_count,
                     "challenge_count": item.challenge_count}
                    for item in history
                ],
                "revision_events": event_rows,
                "current_status": current.status,
                "truth_status": "NOT_ESTABLISHED",
            },
            "evaluation_method": "bounded_prediction_comparison",
        }
        row = _record(
            record_id=f"claim:{session_id}:{cid}", record_type="claim",
            payload=payload, origin_node=origin_node,
            parents=[source_ref], source_refs=[source_ref],
        )
        blob = archive.put_record(row)
        claim_records.append(row)
        claim_blobs.append(blob)
        revisions_by_candidate[cid] = blob

    event_record = _record(
        record_id=f"learning-event:{session_id}", record_type="learning_event",
        origin_node=origin_node,
        parents=[source_ref] + [_ref(item) for item in claim_records],
        source_refs=[source_ref],
        payload={
            "event_type": "EVALUATE",
            "input_digests": [source_object_digest],
            "output_refs": [_ref(item) for item in claim_records],
            "method": "bounded_numeric_induction_and_discriminating_tests",
            "method_version": "0.1.0",
            "model_version": report.hypothesis_language,
            "evaluation_status": "PARTIAL",
        },
    )
    event_blob_digest = archive.put_record(event_record)

    occurred_at = _now()
    ledger_event = event_ledger.append(
        operation_id=operation_id,
        event_id=f"learning-cycle-event:{session_id}",
        event_type="LEARNING_CYCLE_PERSISTED",
        occurred_at=occurred_at,
        actor=origin_node,
        payload={
            "session_id": session_id,
            "source_object_digest": source_object_digest,
            "source_record_blob_digest": source_blob_digest,
            "candidate_record_blob_digests": claim_blobs,
            "learning_event_record_blob_digest": event_blob_digest,
            "candidate_snapshot_digest": candidate_snapshot_digest,
            "truth_status": "NOT_ESTABLISHED",
        },
    )
    return {
        "session_id": session_id,
        "source_object_digest": source_object_digest,
        "source_record": source_record,
        "source_record_blob_digest": source_blob_digest,
        "candidate_records": claim_records,
        "candidate_record_blob_digests": claim_blobs,
        "learning_event_record": event_record,
        "learning_event_record_blob_digest": event_blob_digest,
        "ledger_event": ledger_event,
    }


def restore_candidate_ledger(*, candidate_record_blob_digests: Iterable[str],
                              archive: KnowledgeArchive) -> CandidateRevisionLedger:
    """Rebuild the append-only candidate ledger from archived candidate claims."""
    candidates, events, seen = [], [], set()
    for digest in candidate_record_blob_digests:
        record = archive.get_record(digest)
        if record["record_type"] != "claim":
            raise LearningPersistenceError("candidate archive entry must be a claim")
        qualifiers = record["payload"].get("qualifiers")
        if not isinstance(qualifiers, dict):
            raise LearningPersistenceError("candidate claim is missing qualifiers")
        spec = qualifiers.get("candidate_spec")
        history = qualifiers.get("revision_history")
        rows = qualifiers.get("revision_events")
        if not isinstance(spec, dict) or not isinstance(history, list) or not isinstance(rows, list):
            raise LearningPersistenceError("candidate claim snapshot is incomplete")
        candidates.append(spec)
        for wrapped in rows:
            if not isinstance(wrapped, dict) or set(wrapped) != {"sequence", "event"}:
                raise LearningPersistenceError("invalid ordered revision event")
            sequence = wrapped["sequence"]
            row = wrapped["event"]
            if type(sequence) is not int or sequence < 0 or not isinstance(row, dict):
                raise LearningPersistenceError("invalid revision event sequence or payload")
            event_id = row.get("event_id")
            if event_id in seen:
                raise LearningPersistenceError(f"duplicate archived revision event: {event_id}")
            seen.add(event_id)
            events.append((sequence, row))
    events.sort(key=lambda item: item[0])
    if [item[0] for item in events] != list(range(len(events))):
        raise LearningPersistenceError("revision event sequence has gaps or duplicates")
    restored = CandidateRevisionLedger.restore({
        "schema_version": 1, "candidates": candidates, "events": [row for _, row in events],
    })
    # Verify that replay reproduces every archived revision projection.
    for digest in candidate_record_blob_digests:
        record = archive.get_record(digest)
        q = record["payload"]["qualifiers"]
        cid = q["candidate_spec"]["candidate_id"]
        actual = [
            {"revision_id": item.revision_id, "version": item.version,
             "previous_revision_id": item.previous_revision_id,
             "event_id": item.event_id, "relation": item.relation,
             "status": item.status, "support_count": item.support_count,
             "challenge_count": item.challenge_count}
            for item in restored.history(cid)
        ]
        if actual != q["revision_history"]:
            raise LearningPersistenceError(f"revision replay mismatch for candidate {cid}")
    return restored
