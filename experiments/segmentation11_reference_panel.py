"""SEGMENTATION-11 blind reference-panel workflow prototype.

This component separates reviewer packets and immutable submissions. Agreement
is not truth; third-party dispositions are recorded but never auto-promoted to
ADJUDICATED_REFERENCE. Synthetic fixtures only; no OS-level isolation/auth.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import tempfile
from pathlib import Path
from typing import Any

SCHEMA = "NCA-SEG11-REFERENCE-PANEL-01"
DECISIONS = {"UNIT", "NOT_UNIT", "AMBIGUOUS", "UNKNOWN"}
ITEM_KEYS = {"item_id", "context_family_id", "raw_text", "context"}
GENESIS = "0" * 64


class ReferencePanelError(ValueError):
    pass


def _bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_bytes(value)).hexdigest()


def _text(value: Any, name: str, limit: int = 5000) -> str:
    if not isinstance(value, str) or not value or value != value.strip() or len(value) > limit:
        raise ReferencePanelError(f"{name} must be non-empty, trimmed, bounded text")
    return value


def prepare_panel(*, items: list[dict], reviewer_ids: list[str],
                  third_reviewer_id: str, protocol_version: str,
                  randomization_seed: int) -> dict:
    """Prepare separately addressed reviewer packets and evaluator-only manifest."""
    if not isinstance(items, list) or not items:
        raise ReferencePanelError("items must be a non-empty list")
    if len(reviewer_ids) != 2 or len(set(reviewer_ids)) != 2:
        raise ReferencePanelError("exactly two distinct primary reviewers are required")
    reviewers = [_text(x, "reviewer_id", 200) for x in reviewer_ids]
    third = _text(third_reviewer_id, "third_reviewer_id", 200)
    if third in reviewers:
        raise ReferencePanelError("third reviewer must be distinct from primary reviewers")
    version = _text(protocol_version, "protocol_version", 100)
    if type(randomization_seed) is not int or randomization_seed < 0:
        raise ReferencePanelError("randomization_seed must be a non-negative integer")

    normalized, ids, families = [], set(), set()
    for item in items:
        if not isinstance(item, dict) or set(item) != ITEM_KEYS:
            raise ReferencePanelError("each item must contain exactly the declared fields")
        item_id = _text(item["item_id"], "item_id", 200)
        family = _text(item["context_family_id"], "context_family_id", 200)
        _text(item["raw_text"], "raw_text")
        _text(item["context"], "context")
        if item_id in ids or family in families:
            raise ReferencePanelError("item IDs and context families must be unique")
        ids.add(item_id)
        families.add(family)
        normalized.append({k: item[k] for k in sorted(ITEM_KEYS)})

    packets = {}
    packet_digests = {}
    for reviewer in reviewers:
        packet_items = list(normalized)
        seed_material = f"{randomization_seed}:{version}:{reviewer}".encode()
        reviewer_seed = int.from_bytes(hashlib.sha256(seed_material).digest()[:8], "big")
        random.Random(reviewer_seed).shuffle(packet_items)
        packet = {
            "schema": SCHEMA,
            "packet_type": "PRIMARY_BLIND_REVIEW",
            "protocol_version": version,
            "reviewer_id": reviewer,
            "items": packet_items,
        }
        packet["packet_sha256"] = _digest(packet)
        packets[reviewer] = packet
        packet_digests[reviewer] = packet["packet_sha256"]

    manifest_core = {
        "schema": SCHEMA,
        "protocol_version": version,
        "item_ids": sorted(ids),
        "context_family_ids": sorted(families),
        "primary_reviewer_ids": sorted(reviewers),
        "third_reviewer_id": third,
        "randomization_seed": randomization_seed,
        "packet_sha256_by_reviewer": packet_digests,
        "items_sha256": _digest(normalized),
    }
    manifest = dict(manifest_core)
    manifest["manifest_sha256"] = _digest(manifest_core)
    return {"reviewer_packets": packets, "evaluator_manifest": manifest}


def make_submission(*, packet: dict, responses: dict[str, dict]) -> dict:
    """Create a reviewer submission without accepting peer or reference data."""
    if not isinstance(packet, dict) or packet.get("schema") != SCHEMA:
        raise ReferencePanelError("unsupported reviewer packet")
    packet_core = {k: v for k, v in packet.items() if k != "packet_sha256"}
    if packet.get("packet_sha256") != _digest(packet_core):
        raise ReferencePanelError("reviewer packet digest mismatch")
    ids = {item["item_id"] for item in packet["items"]}
    if not isinstance(responses, dict) or set(responses) != ids:
        raise ReferencePanelError("responses must cover each assigned item exactly once")
    records = []
    for item_id in sorted(ids):
        response = responses[item_id]
        if not isinstance(response, dict) or set(response) != {"decision", "rationale"}:
            raise ReferencePanelError("each response requires decision and rationale only")
        if response["decision"] not in DECISIONS:
            raise ReferencePanelError("unsupported decision")
        rationale = _text(response["rationale"], "rationale", 2000)
        records.append({"item_id": item_id, "decision": response["decision"],
                        "rationale": rationale})
    submission = {
        "schema": SCHEMA,
        "submission_type": packet["packet_type"],
        "reviewer_id": packet["reviewer_id"],
        "protocol_version": packet["protocol_version"],
        "packet_sha256": packet["packet_sha256"],
        "responses": records,
    }
    submission["submission_sha256"] = _digest(submission)
    return submission


def _validate_submission(submission: dict, *, reviewer_id: str,
                         packet_digest: str, item_ids: set[str],
                         submission_type: str) -> dict[str, dict]:
    if not isinstance(submission, dict) or submission.get("schema") != SCHEMA:
        raise ReferencePanelError("unsupported submission")
    core = {k: v for k, v in submission.items() if k != "submission_sha256"}
    if submission.get("submission_sha256") != _digest(core):
        raise ReferencePanelError("submission digest mismatch")
    if (submission.get("reviewer_id") != reviewer_id
            or submission.get("packet_sha256") != packet_digest
            or submission.get("submission_type") != submission_type):
        raise ReferencePanelError("submission identity, packet, or type mismatch")
    responses = submission.get("responses")
    if not isinstance(responses, list):
        raise ReferencePanelError("submission responses must be an array")
    result = {}
    for row in responses:
        if not isinstance(row, dict) or set(row) != {"item_id", "decision", "rationale"}:
            raise ReferencePanelError("malformed submission response")
        item_id = row["item_id"]
        if item_id in result or item_id not in item_ids or row["decision"] not in DECISIONS:
            raise ReferencePanelError("duplicate, unknown, or invalid response")
        _text(row["rationale"], "rationale", 2000)
        result[item_id] = row
    if set(result) != item_ids:
        raise ReferencePanelError("submission is incomplete")
    return result


def prepare_resolution_packet(*, prepared: dict, sealed_submissions: list[dict]) -> dict:
    """Reveal only disputed item contexts to a distinct third reviewer."""
    manifest = prepared.get("evaluator_manifest") if isinstance(prepared, dict) else None
    packets = prepared.get("reviewer_packets") if isinstance(prepared, dict) else None
    if not isinstance(manifest, dict) or not isinstance(packets, dict):
        raise ReferencePanelError("invalid prepared panel")
    reviewers = manifest["primary_reviewer_ids"]
    if not isinstance(sealed_submissions, list) or len(sealed_submissions) != 2:
        raise ReferencePanelError("exactly two sealed primary submissions are required")
    by_reviewer = {}
    for submission in sealed_submissions:
        reviewer = submission.get("reviewer_id") if isinstance(submission, dict) else None
        if reviewer in by_reviewer:
            raise ReferencePanelError("duplicate primary reviewer submission")
        by_reviewer[reviewer] = submission
    if set(by_reviewer) != set(reviewers):
        raise ReferencePanelError("both assigned primary reviewers must submit")
    validated = {}
    for reviewer in reviewers:
        packet = packets[reviewer]
        validated[reviewer] = _validate_submission(
            by_reviewer[reviewer], reviewer_id=reviewer,
            packet_digest=packet["packet_sha256"],
            item_ids=set(manifest["item_ids"]),
            submission_type="PRIMARY_BLIND_REVIEW",
        )
    disputed = [item_id for item_id in manifest["item_ids"]
                if validated[reviewers[0]][item_id]["decision"]
                != validated[reviewers[1]][item_id]["decision"]]
    source_items = {item["item_id"]: item for packet in packets.values()
                    for item in packet["items"]}
    resolution_items = [source_items[item_id] for item_id in disputed]
    packet = {
        "schema": SCHEMA,
        "packet_type": "THIRD_PARTY_RESOLUTION",
        "protocol_version": manifest["protocol_version"],
        "reviewer_id": manifest["third_reviewer_id"],
        "primary_submissions_sealed": True,
        "items": resolution_items,
    }
    packet["packet_sha256"] = _digest(packet)
    return packet


def evaluate_panel(*, prepared: dict, sealed_submissions: list[dict],
                   resolution_submission: dict | None = None) -> dict:
    """Compare sealed primary reviews; third-party outcomes remain non-reference."""
    manifest = prepared.get("evaluator_manifest") if isinstance(prepared, dict) else None
    packets = prepared.get("reviewer_packets") if isinstance(prepared, dict) else None
    if not isinstance(manifest, dict) or not isinstance(packets, dict):
        raise ReferencePanelError("invalid prepared panel")
    if _digest({k: v for k, v in manifest.items() if k != "manifest_sha256"}) != manifest.get("manifest_sha256"):
        raise ReferencePanelError("evaluator manifest digest mismatch")
    if not isinstance(sealed_submissions, list) or len(sealed_submissions) != 2:
        raise ReferencePanelError("exactly two primary submissions are required")
    reviewers = manifest["primary_reviewer_ids"]
    by_reviewer = {}
    for submission in sealed_submissions:
        reviewer = submission.get("reviewer_id") if isinstance(submission, dict) else None
        if reviewer in by_reviewer:
            raise ReferencePanelError("duplicate primary submission")
        by_reviewer[reviewer] = submission
    if set(by_reviewer) != set(reviewers):
        raise ReferencePanelError("primary reviewer assignment mismatch")
    validated = {}
    for reviewer in reviewers:
        validated[reviewer] = _validate_submission(
            by_reviewer[reviewer], reviewer_id=reviewer,
            packet_digest=packets[reviewer]["packet_sha256"],
            item_ids=set(manifest["item_ids"]),
            submission_type="PRIMARY_BLIND_REVIEW",
        )
    resolution_rows = {}
    disputed = []
    for item_id in manifest["item_ids"]:
        left = validated[reviewers[0]][item_id]
        right = validated[reviewers[1]][item_id]
        if left["decision"] == right["decision"]:
            status = "PANEL_AGREEMENT_NOT_REFERENCE"
        else:
            status = "DISAGREEMENT_REQUIRES_THIRD_REVIEW"
            disputed.append(item_id)
        resolution_rows[item_id] = {
            "reviewer_decisions": {
                reviewers[0]: left["decision"],
                reviewers[1]: right["decision"],
            },
            "panel_status": status,
            "reference_status": "NOT_PROMOTED",
        }

    if resolution_submission is not None:
        packet = prepare_resolution_packet(prepared=prepared, sealed_submissions=sealed_submissions)
        if not packet["items"]:
            raise ReferencePanelError("no disputed items require third-party review")
        rows = _validate_submission(
            resolution_submission, reviewer_id=manifest["third_reviewer_id"],
            packet_digest=packet["packet_sha256"],
            item_ids=set(disputed), submission_type="THIRD_PARTY_RESOLUTION",
        )
        for item_id, row in rows.items():
            resolution_rows[item_id]["third_party_disposition"] = row["decision"]
            resolution_rows[item_id]["third_party_rationale"] = row["rationale"]
            resolution_rows[item_id]["panel_status"] = (
                "AMBIGUOUS_PRESERVED" if row["decision"] == "AMBIGUOUS"
                else "UNKNOWN_PRESERVED" if row["decision"] == "UNKNOWN"
                else "THIRD_PARTY_DISPOSITION_RECORDED"
            )
            resolution_rows[item_id]["reference_status"] = "NOT_PROMOTED"

    return {
        "schema": SCHEMA,
        "protocol_version": manifest["protocol_version"],
        "manifest_sha256": manifest["manifest_sha256"],
        "primary_submission_sha256": {
            reviewer: by_reviewer[reviewer]["submission_sha256"] for reviewer in reviewers
        },
        "items": resolution_rows,
        "adjudicated_reference_count": 0,
        "limitations": [
            "Primary agreement is not treated as truth.",
            "Third-party disposition is recorded, not automatically promoted to reference.",
            "Synthetic fixture logic does not provide OS-level isolation or reviewer authentication.",
        ],
    }


def append_ledger_event(ledger: list[dict], event: dict) -> list[dict]:
    """Return a new hash-chained ledger; existing events are never mutated."""
    if not isinstance(ledger, list) or not isinstance(event, dict) or not event:
        raise ReferencePanelError("ledger and event must be valid objects")
    previous = GENESIS
    for index, row in enumerate(ledger):
        if not isinstance(row, dict) or set(row) != {"sequence", "previous_sha256", "event", "event_sha256"}:
            raise ReferencePanelError("malformed ledger event")
        if row["sequence"] != index + 1 or row["previous_sha256"] != previous:
            raise ReferencePanelError("ledger sequence or previous hash mismatch")
        expected = _digest({"sequence": row["sequence"],
                            "previous_sha256": row["previous_sha256"],
                            "event": row["event"]})
        if row["event_sha256"] != expected:
            raise ReferencePanelError("ledger event digest mismatch")
        previous = row["event_sha256"]
    record = {"sequence": len(ledger) + 1, "previous_sha256": previous, "event": event}
    record["event_sha256"] = _digest(record)
    return [*ledger, record]


class DurableReferencePanelLedger:
    """Single-host durable append-only ledger with process locking and fsync.

    This is a local reference implementation, not a distributed consensus log.
    The lock file must reside on a filesystem with reliable POSIX flock semantics.
    """

    STORE_SCHEMA = "NCA-SEG11-REFERENCE-PANEL-LEDGER-01"

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.lock_path = self.path.with_suffix(self.path.suffix + ".lock")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock_path.touch(exist_ok=True)
        self._initialize()

    def _locked(self):
        import fcntl
        class Lock:
            def __init__(inner, lock_path):
                inner.lock_path = lock_path
                inner.handle = None
            def __enter__(inner):
                inner.handle = open(inner.lock_path, "r+b")
                fcntl.flock(inner.handle.fileno(), fcntl.LOCK_EX)
                return inner
            def __exit__(inner, exc_type, exc, tb):
                fcntl.flock(inner.handle.fileno(), fcntl.LOCK_UN)
                inner.handle.close()
        return Lock(self.lock_path)

    def _initialize(self) -> None:
        with self._locked():
            if self.path.exists():
                self._read_unlocked()
            else:
                self._write_unlocked({"schema": self.STORE_SCHEMA, "events": []})

    def _read_unlocked(self) -> dict:
        if not self.path.exists():
            return {"schema": self.STORE_SCHEMA, "events": []}
        try:
            state = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ReferencePanelError("durable ledger is unreadable") from exc
        if not isinstance(state, dict) or set(state) != {"schema", "events"}:
            raise ReferencePanelError("durable ledger has invalid top-level schema")
        if state["schema"] != self.STORE_SCHEMA or not isinstance(state["events"], list):
            raise ReferencePanelError("durable ledger schema mismatch")
        # Reuse the in-memory verifier to validate every persisted hash link.
        append_ledger_event(state["events"], {"type": "_VALIDATION_SENTINEL"})
        return state

    def _write_unlocked(self, state: dict) -> None:
        payload = _bytes(state) + bytes([10])
        fd, temp_name = tempfile.mkstemp(prefix=self.path.name + ".", suffix=".tmp",
                                         dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, self.path)
            dir_fd = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    def snapshot(self) -> dict:
        with self._locked():
            state = self._read_unlocked()
            return json.loads(_bytes(state).decode("utf-8"))

    def record_panel_prepared(self, prepared: dict) -> dict:
        manifest = prepared.get("evaluator_manifest") if isinstance(prepared, dict) else None
        packets = prepared.get("reviewer_packets") if isinstance(prepared, dict) else None
        if not isinstance(manifest, dict) or not isinstance(packets, dict):
            raise ReferencePanelError("invalid prepared panel")
        core = {k: v for k, v in manifest.items() if k != "manifest_sha256"}
        if manifest.get("manifest_sha256") != _digest(core):
            raise ReferencePanelError("evaluator manifest digest mismatch")
        expected = set(manifest["primary_reviewer_ids"])
        if set(packets) != expected:
            raise ReferencePanelError("reviewer packet assignments mismatch")
        packet_digests = {}
        for reviewer, packet in packets.items():
            packet_core = {k: v for k, v in packet.items() if k != "packet_sha256"}
            if packet.get("reviewer_id") != reviewer or packet.get("packet_sha256") != _digest(packet_core):
                raise ReferencePanelError("reviewer packet integrity failure")
            packet_digests[reviewer] = packet["packet_sha256"]
        if packet_digests != manifest["packet_sha256_by_reviewer"]:
            raise ReferencePanelError("reviewer packet manifest mismatch")
        return self._append_event(
            event_id="panel-prepared:" + manifest["manifest_sha256"],
            event={"type": "PANEL_PREPARED", "manifest": manifest,
                   "reviewer_packets": packets,
                   "packet_sha256_by_reviewer": packet_digests},
        )

    def _panel_events(self, manifest_sha256: str) -> list[dict]:
        events = self.snapshot()["events"]
        return [row["event"] for row in events
                if row["event"].get("manifest_sha256") == manifest_sha256
                or (row["event"].get("type") == "PANEL_PREPARED"
                    and row["event"].get("manifest", {}).get("manifest_sha256") == manifest_sha256)]

    def record_submission(self, submission: dict) -> dict:
        if not isinstance(submission, dict) or submission.get("schema") != SCHEMA:
            raise ReferencePanelError("unsupported submission")
        core = {k: v for k, v in submission.items() if k != "submission_sha256"}
        digest = submission.get("submission_sha256")
        if not isinstance(digest, str) or digest != _digest(core):
            raise ReferencePanelError("submission digest mismatch")
        reviewer = _text(submission.get("reviewer_id"), "reviewer_id", 200)
        matches = [event for event in self.snapshot()["events"]
                   if event["event"].get("type") == "PANEL_PREPARED"
                   and event["event"].get("manifest", {}).get("protocol_version") == submission.get("protocol_version")
                   and reviewer in event["event"].get("manifest", {}).get("primary_reviewer_ids", [])
                   and event["event"].get("packet_sha256_by_reviewer", {}).get(reviewer) == submission.get("packet_sha256")]
        if len(matches) != 1:
            raise ReferencePanelError("submission does not match one prepared primary reviewer packet")
        manifest = matches[0]["event"]["manifest"]
        existing = [row["event"] for row in self.snapshot()["events"]
                    if row["event"].get("type") == "REVIEW_SUBMITTED"
                    and row["event"].get("manifest_sha256") == manifest["manifest_sha256"]
                    and row["event"].get("reviewer_id") == reviewer]
        if existing and existing[0].get("submission_sha256") != digest:
            raise ReferencePanelError("primary reviewer submission is already sealed")
        return self._append_event(
            event_id="submission:" + digest,
            event={"type": "REVIEW_SUBMITTED", "manifest_sha256": manifest["manifest_sha256"],
                   "reviewer_id": reviewer, "packet_sha256": submission.get("packet_sha256"),
                   "submission_sha256": digest, "submission": submission},
        )

    def record_resolution_submission(self, *, prepared: dict,
                                     primary_submissions: list[dict],
                                     resolution_submission: dict) -> dict:
        packet = prepare_resolution_packet(prepared=prepared, sealed_submissions=primary_submissions)
        if not packet["items"]:
            raise ReferencePanelError("no disputed items require third-party review")
        _validate_submission(
            resolution_submission, reviewer_id=packet["reviewer_id"],
            packet_digest=packet["packet_sha256"],
            item_ids={item["item_id"] for item in packet["items"]},
            submission_type="THIRD_PARTY_RESOLUTION",
        )
        manifest = prepared["evaluator_manifest"]
        ledger_events = [row["event"] for row in self.snapshot()["events"]]
        prepared_events = [event for event in ledger_events
                           if event.get("type") == "PANEL_PREPARED"
                           and event.get("manifest", {}).get("manifest_sha256") == manifest["manifest_sha256"]]
        if len(prepared_events) != 1:
            raise ReferencePanelError("panel must be durably prepared before resolution")
        durable_primary = {event.get("reviewer_id"): event.get("submission_sha256")
                           for event in ledger_events
                           if event.get("type") == "REVIEW_SUBMITTED"
                           and event.get("manifest_sha256") == manifest["manifest_sha256"]}
        supplied_primary = {submission.get("reviewer_id"): submission.get("submission_sha256")
                            for submission in primary_submissions}
        if durable_primary != supplied_primary:
            raise ReferencePanelError("both primary submissions must be durably sealed before resolution")
        existing_resolution = [event for event in ledger_events
                               if event.get("type") == "THIRD_PARTY_REVIEW_SUBMITTED"
                               and event.get("manifest_sha256") == manifest["manifest_sha256"]]
        digest = resolution_submission["submission_sha256"]
        if existing_resolution and existing_resolution[0].get("submission_sha256") != digest:
            raise ReferencePanelError("third-party resolution submission is already sealed")
        return self._append_event(
            event_id="resolution:" + digest,
            event={"type": "THIRD_PARTY_REVIEW_SUBMITTED",
                   "manifest_sha256": manifest["manifest_sha256"],
                   "reviewer_id": packet["reviewer_id"],
                   "packet_sha256": packet["packet_sha256"],
                   "submission_sha256": digest,
                   "resolved_item_ids": sorted(item["item_id"] for item in packet["items"]),
                   "submission": resolution_submission},
        )

    def record_evaluation(self, result: dict) -> dict:
        if not isinstance(result, dict) or result.get("schema") != SCHEMA:
            raise ReferencePanelError("unsupported panel evaluation")
        manifest_digest = result.get("manifest_sha256")
        if not isinstance(manifest_digest, str) or len(manifest_digest) != 64:
            raise ReferencePanelError("evaluation has no valid manifest digest")
        if result.get("adjudicated_reference_count") != 0 or any(
                row.get("reference_status") != "NOT_PROMOTED"
                for row in result.get("items", {}).values()):
            raise ReferencePanelError("panel evaluation cannot promote reference truth")
        events = self.snapshot()["events"]
        prepared = [row["event"] for row in events
                    if row["event"].get("type") == "PANEL_PREPARED"
                    and row["event"].get("manifest", {}).get("manifest_sha256") == manifest_digest]
        if len(prepared) != 1:
            raise ReferencePanelError("evaluation requires one durable PANEL_PREPARED event")
        manifest = prepared[0]["manifest"]
        prepared_bundle = {"evaluator_manifest": manifest,
                           "reviewer_packets": prepared[0].get("reviewer_packets")}
        if not isinstance(prepared_bundle["reviewer_packets"], dict):
            raise ReferencePanelError("durable prepared panel is missing reviewer packets")
        reviewers = manifest["primary_reviewer_ids"]
        submission_events = [row["event"] for row in events
                             if row["event"].get("type") == "REVIEW_SUBMITTED"
                             and row["event"].get("manifest_sha256") == manifest_digest]
        submissions = {event.get("reviewer_id"): event.get("submission")
                       for event in submission_events}
        if len(submission_events) != 2 or set(submissions) != set(reviewers):
            raise ReferencePanelError("evaluation blocked until both primary reviews are durably submitted exactly once")
        for reviewer in reviewers:
            submission = submissions[reviewer]
            if result.get("primary_submission_sha256", {}).get(reviewer) != submission.get("submission_sha256"):
                raise ReferencePanelError("evaluation primary submission digest mismatch")
        resolution_events = [row["event"] for row in events
                             if row["event"].get("type") == "THIRD_PARTY_REVIEW_SUBMITTED"
                             and row["event"].get("manifest_sha256") == manifest_digest]
        if len(resolution_events) > 1:
            raise ReferencePanelError("third-party review may be sealed only once")
        resolution_submission = resolution_events[0]["submission"] if resolution_events else None
        expected_result = evaluate_panel(
            prepared=prepared_bundle,
            sealed_submissions=[submissions[reviewers[0]], submissions[reviewers[1]]],
            resolution_submission=resolution_submission,
        )
        if any(row.get("panel_status") == "DISAGREEMENT_REQUIRES_THIRD_REVIEW"
               for row in expected_result["items"].values()):
            raise ReferencePanelError("evaluation blocked until third-party review covers every disputed item")
        if expected_result != result:
            raise ReferencePanelError("evaluation result does not match sealed reviewer evidence")
        result_digest = _digest(result)
        return self._append_event(
            event_id="evaluation:" + result_digest,
            event={"type": "PANEL_EVALUATED", "manifest_sha256": manifest_digest,
                   "result_sha256": result_digest, "result": result},
        )

    def append(self, *, event_id: str, event: dict) -> dict:
        if isinstance(event, dict) and event.get("type") in {
                "PANEL_PREPARED", "REVIEW_SUBMITTED",
                "THIRD_PARTY_REVIEW_SUBMITTED", "PANEL_EVALUATED"}:
            raise ReferencePanelError("protected lifecycle events require their gated recording methods")
        return self._append_event(event_id=event_id, event=event)

    def _append_event(self, *, event_id: str, event: dict) -> dict:
        event_id = _text(event_id, "event_id", 200)
        if not isinstance(event, dict) or not event:
            raise ReferencePanelError("event must be a non-empty object")
        with self._locked():
            state = self._read_unlocked()
            for row in state["events"]:
                if row["event"].get("event_id") == event_id:
                    if row["event"] == {"event_id": event_id, **event}:
                        return dict(row)
                    raise ReferencePanelError("event_id already exists with different payload")
            ledger_event = {"event_id": event_id, **event}
            if len(ledger_event) != len(event) + 1:
                raise ReferencePanelError("event payload must not define event_id")
            updated = append_ledger_event(state["events"], ledger_event)
            state["events"] = updated
            self._write_unlocked(state)
            return dict(updated[-1])
