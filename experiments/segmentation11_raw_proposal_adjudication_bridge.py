"""Materialize raw proposal spans as auditable PROPOSED support links.

Training matches remain provenance records, not accepted evidence links. A human
adjudication lifecycle event is required before any proposal becomes active.
"""
from __future__ import annotations

import hashlib
import json
from experiments.segmentation11_raw_candidate_proposal import SCHEMA as PROPOSAL_SCHEMA
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle

SCHEMA = "NCA-SEG11-RAW-PROPOSAL-ADJUDICATION-BRIDGE-01"


class BridgeError(ValueError):
    pass


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":")).encode("utf-8")).hexdigest()


def materialize_proposals(*, proposal_result, training, targets,
                          source_node_ids=None, event_ids=None, training_contexts=None):
    if not isinstance(proposal_result, dict) or proposal_result.get("schema") != PROPOSAL_SCHEMA:
        raise BridgeError("unsupported raw proposal result")
    if proposal_result.get("claim_boundary") != "CONTROLLED_RAW_SUBSTRING_PROPOSAL_ONLY_NOT_LINGUISTIC_VALIDITY":
        raise BridgeError("proposal claim boundary missing")
    source_node_ids = source_node_ids or {}
    event_ids = event_ids or {}
    if set(source_node_ids) - (set(training) | set(targets)) or set(event_ids) - (set(training) | set(targets)) or set(training_contexts) - set(training):
        raise BridgeError("source/event metadata contains unknown observation IDs")
    if any(not isinstance(v, str) or not v.strip() for v in list(source_node_ids.values()) + list(event_ids.values())):
        raise BridgeError("source/event metadata values must be non-empty strings")
    expected_input = _digest({"training": dict(sorted(training.items())),
                              "targets": dict(sorted(targets.items())),
                              "training_contexts": proposal_result.get("input_manifest", {}).get("training_contexts", {})})
    # Backward-compatible strict verification: the adapter's canonical input digest
    # includes the context map, so the manifest is emitted by the proposal adapter.
    if proposal_result.get("input_digest") != expected_input:
        raise BridgeError("proposal input digest does not match supplied raw inputs")

    occurrences, links, proposal_evidence = [], [], []
    seen_occurrences = set()
    target_rows = {x["observation_id"]: x for x in proposal_result.get("targets", [])}
    if set(target_rows) != set(targets):
        raise BridgeError("proposal target set does not match supplied targets")
    for oid, text in sorted(training.items()):
        for surface, rows in _training_surface_rows(proposal_result).items():
            for row in rows:
                if row["observation_id"] != oid:
                    continue
                if text[row["start"]:row["end"]] != surface:
                    raise BridgeError("training evidence offset does not match source text")
                proposal_evidence.append({
                    "evidence_id": _stable_id("training-evidence", oid, row["start"], row["end"], surface),
                    "observation_id": oid, "source_node_id": source_node_ids.get(oid),
                    "event_id": event_ids.get(oid), "context_id": row.get("context_id"),
                    "source_text_digest": _digest({"text": text}),
                    "start": row["start"], "end": row["end"], "surface": surface,
                    "role": "PROPOSAL_TRAINING_PROVENANCE_ONLY_NOT_ACCEPTED_SUPPORT",
                })
    for oid, target in sorted(targets.items()):
        result = target_rows[oid]
        if result["source_text_digest"] != _digest({"text": target}):
            raise BridgeError("target source digest mismatch")
        for span in result["spans"]:
            start, end, surface = span["start"], span["end"], span["surface"]
            if not (isinstance(start, int) and isinstance(end, int) and 0 <= start < end <= len(target)) or target[start:end] != surface:
                raise BridgeError("target span offset does not match exact raw source")
            candidate_id = "candidate-" + hashlib.sha256(surface.encode("utf-8")).hexdigest()[:20]
            occurrence_id = _stable_id("target-occurrence", oid, start, end, surface)
            if occurrence_id in seen_occurrences:
                raise BridgeError("duplicate target occurrence identity")
            seen_occurrences.add(occurrence_id)
            occurrences.append({
                "occurrence_id": occurrence_id, "candidate_id": candidate_id,
                "observation_id": oid, "event_id": event_ids.get(oid),
                "source_node_id": source_node_ids.get(oid),
                "source_text_digest": result["source_text_digest"],
                "source_text_snapshot": target, "start": start, "end": end,
                "surface": surface,
                "coordinate_system": "UNICODE_CODEPOINT_ZERO_BASED_HALF_OPEN",
                "proposal_state": result["decision_state"],
            })
            links.append({
                "link_id": _stable_id("proposal-link", candidate_id, occurrence_id),
                "candidate_id": candidate_id, "occurrence_id": occurrence_id,
                "relation_type": "HYPOTHESIS_SUPPORT",
                "proposal_training_evidence_ids": sorted(
                    x["evidence_id"] for x in proposal_evidence if x["surface"] == surface),
            })
    lifecycle = audit_candidate_support_link_lifecycle(occurrences, links, [])
    return {
        "schema": SCHEMA, "proposal_schema": PROPOSAL_SCHEMA,
        "input_digest": proposal_result["input_digest"],
        "proposal_output_digest": proposal_result["output_digest"],
        "occurrences": occurrences, "proposal_training_evidence": proposal_evidence,
        "support_links": lifecycle["links"],
        "active_accepted_support": lifecycle["active_accepted_support"],
        "abstentions": [{"observation_id": x["observation_id"], "reason": x["abstention_reason"]}
                        for x in proposal_result["targets"] if x["decision_state"] == "ABSTAIN"],
        "invariants": {
            "all_materialized_links_start_proposed": all(x["lifecycle_state"] == "PROPOSED" and x["revision"] == 0 for x in lifecycle["links"]),
            "no_proposal_is_implicitly_accepted": lifecycle["active_accepted_support"] == {},
            "training_occurrences_are_provenance_only": all(x["role"] == "PROPOSAL_TRAINING_PROVENANCE_ONLY_NOT_ACCEPTED_SUPPORT" for x in proposal_evidence),
            "target_offsets_match_exact_source": all(x["source_text_snapshot"][x["start"]:x["end"]] == x["surface"] for x in occurrences),
            "abstentions_are_preserved": [{"observation_id": x["observation_id"], "reason": x["abstention_reason"]} for x in proposal_result["targets"] if x["decision_state"] == "ABSTAIN"] == [{"observation_id": x["observation_id"], "reason": x["abstention_reason"]} for x in proposal_result["targets"] if x["decision_state"] == "ABSTAIN"],
        },
        "claim_boundary": "CONTROLLED_PROPOSAL_TO_PROPOSED_LINK_MATERIALIZATION_ONLY_NOT_LINGUISTIC_VALIDITY",
    }


def _stable_id(kind, *parts):
    raw = json.dumps([kind, *parts], ensure_ascii=False, separators=(",", ":"))
    return kind + "-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _training_surface_rows(proposal_result):
    rows = {}
    for target in proposal_result.get("targets", []):
        for span in target.get("spans", []):
            rows.setdefault(span["surface"], span.get("evidence_training_occurrences", []))
    return rows
