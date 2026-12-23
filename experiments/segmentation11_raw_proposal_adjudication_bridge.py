"""Materialize raw proposal spans as auditable PROPOSED support links."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from experiments.segmentation11_raw_candidate_proposal import SCHEMA as PROPOSAL_SCHEMA
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle

SCHEMA = "NCA-SEG11-RAW-PROPOSAL-ADJUDICATION-BRIDGE-01"


class BridgeError(ValueError):
    pass


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":")).encode("utf-8")).hexdigest()


def _stable_id(kind, *parts):
    raw = json.dumps([kind, *parts], ensure_ascii=False, separators=(",", ":"))
    return kind + "-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def materialize_proposals(*, proposal_result, training, targets,
                          source_node_ids=None, event_ids=None, training_contexts=None,
                          target_contexts=None, target_timestamps=None,
                          lifecycle_events=()):
    if not isinstance(proposal_result, dict) or proposal_result.get("schema") != PROPOSAL_SCHEMA:
        raise BridgeError("unsupported raw proposal result")
    if proposal_result.get("claim_boundary") != "CONTROLLED_RAW_SUBSTRING_PROPOSAL_ONLY_NOT_LINGUISTIC_VALIDITY":
        raise BridgeError("proposal claim boundary missing")
    core_keys = ("schema", "method", "code_revision", "config", "input_digest",
                 "training_observation_count", "target_observation_count", "targets")
    if any(key not in proposal_result for key in core_keys):
        raise BridgeError("proposal core payload incomplete")
    if _digest({key: proposal_result[key] for key in core_keys}) != proposal_result.get("output_digest"):
        raise BridgeError("proposal output digest mismatch")
    metadata_inputs = {
        "source_node_ids": source_node_ids,
        "event_ids": event_ids,
        "training_contexts": training_contexts,
        "target_contexts": target_contexts,
        "target_timestamps": target_timestamps,
    }
    for name, value in metadata_inputs.items():
        if value is not None and not isinstance(value, dict):
            raise BridgeError(f"{name} must be a mapping when supplied")
    source_node_ids = {} if source_node_ids is None else source_node_ids
    event_ids = {} if event_ids is None else event_ids
    training_contexts = {} if training_contexts is None else training_contexts
    target_contexts = {} if target_contexts is None else target_contexts
    target_timestamps = {} if target_timestamps is None else target_timestamps
    all_ids = set(training) | set(targets)
    if (set(source_node_ids) - all_ids or set(event_ids) - all_ids
            or set(training_contexts) - set(training)
            or set(target_contexts) - set(targets)
            or set(target_timestamps) - set(targets)):
        raise BridgeError("source/event/context/timestamp metadata contains unknown observation IDs")
    metadata_values = (list(source_node_ids.values()) + list(event_ids.values())
                       + list(training_contexts.values()) + list(target_contexts.values())
                       + list(target_timestamps.values()))
    if any(not isinstance(v, str) or not v.strip() for v in metadata_values):
        raise BridgeError("source/event/context/timestamp metadata values must be non-empty strings")
    for value in target_timestamps.values():
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise BridgeError("target timestamps must be timezone-aware ISO-8601 values") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise BridgeError("target timestamps must be timezone-aware ISO-8601 values")
    expected_input = _digest({
        "training": dict(sorted(training.items())),
        "targets": dict(sorted(targets.items())),
        "training_contexts": dict(sorted(training_contexts.items())),
    })
    if proposal_result.get("input_digest") != expected_input:
        raise BridgeError("proposal input digest does not match supplied raw inputs")

    rows = proposal_result.get("targets")
    if not isinstance(rows, list):
        raise BridgeError("proposal targets must be a list")
    target_rows = {x.get("observation_id"): x for x in rows if isinstance(x, dict)}
    if len(target_rows) != len(rows) or set(target_rows) != set(targets):
        raise BridgeError("proposal target set does not match supplied targets")
    for row in target_rows.values():
        state = row.get("decision_state")
        if state == "ABSTAIN":
            if row.get("spans") or row.get("abstention_reason") != "NO_ELIGIBLE_MATCH":
                raise BridgeError("invalid abstention payload")
        elif state == "PROPOSED":
            if not row.get("spans") or row.get("abstention_reason") is not None:
                raise BridgeError("invalid proposal payload")
        else:
            raise BridgeError("unsupported proposal decision state")

    proposal_evidence = []
    surfaces = {}
    for target in rows:
        for span in target["spans"]:
            surfaces.setdefault(span["surface"], span.get("evidence_training_occurrences", []))
    for surface, evidence_rows in sorted(surfaces.items()):
        for row in evidence_rows:
            oid, start, end = row["observation_id"], row["start"], row["end"]
            if oid not in training or not (isinstance(start, int) and isinstance(end, int)
                    and 0 <= start < end <= len(training[oid])) or training[oid][start:end] != surface:
                raise BridgeError("training evidence offset does not match source text")
            if row.get("context_id") != training_contexts.get(oid):
                raise BridgeError("training context provenance mismatch")
            proposal_evidence.append({
                "evidence_id": _stable_id("training-evidence", oid, start, end, surface),
                "observation_id": oid, "source_node_id": source_node_ids.get(oid),
                "event_id": event_ids.get(oid), "context_id": row.get("context_id"),
                "source_text_digest": _digest({"text": training[oid]}),
                "start": start, "end": end, "surface": surface,
                "role": "PROPOSAL_TRAINING_PROVENANCE_ONLY_NOT_ACCEPTED_SUPPORT",
            })

    occurrences, links = [], []
    seen_occurrences = set()
    for oid, target in sorted(targets.items()):
        result = target_rows[oid]
        if result.get("source_text_digest") != _digest({"text": target}):
            raise BridgeError("target source digest mismatch")
        for span in result["spans"]:
            start, end, surface = span["start"], span["end"], span["surface"]
            if (not isinstance(start, int) or not isinstance(end, int)
                    or not 0 <= start < end <= len(target) or target[start:end] != surface):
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
                "timestamp": target_timestamps.get(oid),
                "context": target_contexts.get(oid),
            })
            links.append({
                "link_id": _stable_id("proposal-link", candidate_id, occurrence_id),
                "candidate_id": candidate_id, "occurrence_id": occurrence_id,
                "relation_type": "HYPOTHESIS_SUPPORT",
                "proposal_training_evidence_ids": sorted(
                    x["evidence_id"] for x in proposal_evidence if x["surface"] == surface),
            })
    if not isinstance(lifecycle_events, (list, tuple)):
        raise BridgeError("lifecycle_events must be an explicit event list")
    lifecycle = audit_candidate_support_link_lifecycle(occurrences, links, lifecycle_events)
    abstentions = [{"observation_id": x["observation_id"], "reason": x["abstention_reason"]}
                   for x in rows if x["decision_state"] == "ABSTAIN"]
    return {
        "schema": SCHEMA, "proposal_schema": PROPOSAL_SCHEMA,
        "input_digest": proposal_result["input_digest"],
        "proposal_output_digest": proposal_result["output_digest"],
        "occurrences": occurrences, "proposal_training_evidence": proposal_evidence,
        "support_links": lifecycle["links"],
        "active_accepted_support": lifecycle["active_accepted_support"],
        "abstentions": abstentions,
        "invariants": {
            "links_have_proposed_initial_state": all(
                (not x["lifecycle_history"] and x["revision"] == 0)
                or (x["lifecycle_history"][0]["from_state"] == "PROPOSED"
                    and x["lifecycle_history"][0]["expected_revision"] == 0)
                for x in lifecycle["links"]),
            "no_proposal_is_implicitly_accepted": (lifecycle["active_accepted_support"] == {} if not lifecycle_events else all(x["lifecycle_state"] != "ACCEPTED" or bool(x["lifecycle_history"]) for x in lifecycle["links"])),
            "active_support_requires_explicit_lifecycle_event": all(x["lifecycle_state"] != "ACCEPTED" or any(e["to_state"] == "ACCEPTED" for e in x["lifecycle_history"]) for x in lifecycle["links"]),
            "training_occurrences_are_provenance_only": all(
                x["role"] == "PROPOSAL_TRAINING_PROVENANCE_ONLY_NOT_ACCEPTED_SUPPORT"
                for x in proposal_evidence),
            "target_offsets_match_exact_source": all(
                x["source_text_snapshot"][x["start"]:x["end"]] == x["surface"]
                for x in occurrences),
            "abstentions_are_preserved": len(abstentions) == sum(
                x["decision_state"] == "ABSTAIN" for x in rows),
        },
        "claim_boundary": "CONTROLLED_PROPOSAL_TO_PROPOSED_LINK_MATERIALIZATION_ONLY_NOT_LINGUISTIC_VALIDITY",
    }


def _training_surface_rows(proposal_result):
    rows = {}
    for target in proposal_result.get("targets", []):
        for span in target.get("spans", []):
            rows.setdefault(span["surface"], span.get("evidence_training_occurrences", []))
    return rows
