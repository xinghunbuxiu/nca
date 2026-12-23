"""Explicit, adjudicated association between surface-family candidates and hypotheses.

Surface equality never creates a semantic identity. Associations are append-only
review records; only explicitly ACCEPTED associations enter the semantic view.
This module does not create, merge, or count linguistic evidence.
"""
from __future__ import annotations

from datetime import datetime

SCHEMA = "NCA-SEG11-HYPOTHESIS-IDENTITY-01"
_ALLOWED = {
    "PROPOSED": {"ACCEPTED", "RETRACTED"},
    "ACCEPTED": {"RETRACTED"},
    "RETRACTED": set(),
}


class HypothesisIdentityError(ValueError):
    pass


def _timestamp(value):
    if not isinstance(value, str) or not value:
        raise HypothesisIdentityError("occurred_at must be a timezone-aware ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise HypothesisIdentityError("occurred_at must be a timezone-aware ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise HypothesisIdentityError("occurred_at must be a timezone-aware ISO-8601 timestamp")
    return parsed


def audit_hypothesis_identity(occurrences, associations, lifecycle_events=()):
    """Audit explicit candidate↔hypothesis links without inferring identity.

    Association rows: association_id, candidate_id, hypothesis_id.
    Events: event_id, association_id, from_state, to_state, expected_revision,
    reviewer_id, occurred_at, rationale, evidence_refs.
    """
    occurrence_rows = [dict(row) for row in occurrences]
    candidate_ids = set()
    occurrence_ids = set()
    for row in occurrence_rows:
        for field in ("occurrence_id", "candidate_id"):
            if not isinstance(row.get(field), str) or not row[field]:
                raise HypothesisIdentityError(f"occurrence {field} must be non-empty")
        if row["occurrence_id"] in occurrence_ids:
            raise HypothesisIdentityError("duplicate occurrence_id")
        occurrence_ids.add(row["occurrence_id"])
        candidate_ids.add(row["candidate_id"])

    rows = []
    association_ids = set()
    pairs = set()
    for source in associations:
        row = dict(source)
        aid, cid, hid = (row.get("association_id"), row.get("candidate_id"),
                         row.get("hypothesis_id"))
        if not isinstance(aid, str) or not aid or aid in association_ids:
            raise HypothesisIdentityError("association_id must be unique and non-empty")
        if not isinstance(cid, str) or not cid or cid not in candidate_ids:
            raise HypothesisIdentityError("association references unknown candidate_id")
        if not isinstance(hid, str) or not hid:
            raise HypothesisIdentityError("hypothesis_id must be explicit and non-empty")
        if (cid, hid) in pairs:
            raise HypothesisIdentityError("duplicate candidate-hypothesis association")
        association_ids.add(aid)
        pairs.add((cid, hid))
        row.update({"revision": 0, "lifecycle_state": "PROPOSED", "lifecycle_history": []})
        rows.append(row)

    if not isinstance(lifecycle_events, (list, tuple)):
        raise HypothesisIdentityError("lifecycle_events must be an explicit event list")
    events = [dict(event) if isinstance(event, dict) else None for event in lifecycle_events]
    if any(event is None for event in events):
        raise HypothesisIdentityError("lifecycle event rows must be objects")
    for event in events:
        _timestamp(event.get("occurred_at"))
    event_ids = set()
    by_association = {row["association_id"]: row for row in rows}
    for event in sorted(events, key=lambda item: (_timestamp(item.get("occurred_at")), item.get("event_id") or "")):
        eid, aid = event.get("event_id"), event.get("association_id")
        if not isinstance(eid, str) or not eid or eid in event_ids:
            raise HypothesisIdentityError("event_id must be unique and non-empty")
        if aid not in by_association:
            raise HypothesisIdentityError("lifecycle event references unknown association")
        row = by_association[aid]
        current = row["lifecycle_state"]
        if event.get("from_state") != current or event.get("expected_revision") != row["revision"]:
            raise HypothesisIdentityError("stale association lifecycle revision/state")
        target = event.get("to_state")
        if target not in _ALLOWED[current]:
            raise HypothesisIdentityError("illegal association lifecycle transition")
        reviewer = event.get("reviewer_id")
        rationale = event.get("rationale")
        refs = event.get("evidence_refs")
        if not isinstance(reviewer, str) or not reviewer.strip():
            raise HypothesisIdentityError("reviewer_id must be non-empty")
        if not isinstance(rationale, str) or not rationale.strip():
            raise HypothesisIdentityError("rationale must be non-empty")
        if not isinstance(refs, list) or any(not isinstance(x, str) or not x for x in refs):
            raise HypothesisIdentityError("evidence_refs must be a list of non-empty strings")
        normalized = dict(event)
        normalized["occurred_at"] = _timestamp(event["occurred_at"]).isoformat()
        row["lifecycle_history"].append(normalized)
        row["lifecycle_state"] = target
        row["revision"] += 1
        event_ids.add(eid)

    accepted = [row for row in rows if row["lifecycle_state"] == "ACCEPTED"]
    semantic = {}
    for row in accepted:
        semantic.setdefault(row["hypothesis_id"], set()).add(row["candidate_id"])
    semantic = {
        hid: {
            "candidate_ids": sorted(cids),
            "occurrence_ids": sorted(
                occ["occurrence_id"] for occ in occurrence_rows
                if occ["candidate_id"] in cids
            ),
        }
        for hid, cids in sorted(semantic.items())
    }
    return {
        "schema": SCHEMA,
        "candidate_identity_semantics": "SURFACE_FAMILY_KEY_ONLY",
        "hypothesis_identity_semantics": "EXPLICIT_ID_ONLY_NEVER_DERIVED_FROM_SURFACE",
        "associations": sorted(rows, key=lambda row: row["association_id"]),
        "semantic_hypothesis_projection": semantic,
        "unassigned_candidate_ids": sorted(
            cid for cid in candidate_ids
            if not any(row["candidate_id"] == cid and row["lifecycle_state"] == "ACCEPTED"
                       for row in rows)
        ),
        "totals": {
            "occurrence_count": len(occurrence_rows),
            "candidate_count": len(candidate_ids),
            "association_count": len(rows),
            "accepted_association_count": len(accepted),
            "hypothesis_count": len(semantic),
            "unassigned_candidate_count": sum(
                cid not in {row["candidate_id"] for row in accepted}
                for cid in candidate_ids
            ),
            "independent_evidence_counted_by_this_module": 0,
        },
        "invariants": {
            "surface_equality_does_not_create_associations": True,
            "only_explicitly_accepted_associations_enter_semantic_projection": all(
                row["lifecycle_state"] == "ACCEPTED"
                for row in accepted
            ),
            "occurrence_rows_and_provenance_are_not_mutated": True,
            "identity_associations_are_not_independent_evidence": True,
            "many_to_many_candidate_hypothesis_association_supported": True,
        },
        "claim_boundary": "EXPLICIT_HYPOTHESIS_IDENTITY_ADJUDICATION_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
