"""Explicit, adjudicated occurrence-level association between surface candidates and hypotheses.

Surface equality never creates a semantic identity. Associations are append-only
review records; only explicitly ACCEPTED occurrence assignments enter the semantic
view. This module does not create, merge, or count linguistic evidence.
"""
from __future__ import annotations

from datetime import datetime

from experiments.segmentation11_revision_chained_adjudication import audit_revision_chained_adjudication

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



def audit_hypothesis_identity_with_revision_chain(
    occurrences, associations, submissions, resolutions=()
):
    """Apply the existing append-only multi-reviewer revision chain to identity links.

    Each association is one reviewable occurrence assignment. An unresolved
    disagreement leaves it PROPOSED. Only a complete explicit conflict resolution
    can change the effective assignment state; no majority or last-write-wins rule
    is introduced.
    """
    occurrence_rows = [dict(row) for row in occurrences]
    association_rows = [dict(row) for row in associations]
    base = audit_hypothesis_identity(occurrence_rows, association_rows)
    initial_links = [
        {"link_id": row["association_id"], "state": "PROPOSED", "revision": 0}
        for row in base["associations"]
    ]
    ledger = audit_revision_chained_adjudication(
        initial_links, submissions, resolutions
    )
    effective = ledger["effective_links"]
    rows = []
    for row in base["associations"]:
        updated = dict(row)
        state = effective[row["association_id"]]
        updated["lifecycle_state"] = state["state"]
        updated["revision"] = state["revision"]
        updated["lifecycle_history"] = []
        rows.append(updated)

    accepted = [row for row in rows if row["lifecycle_state"] == "ACCEPTED"]
    projection = {}
    candidate_occurrences = {}
    for row in accepted:
        bucket = projection.setdefault(row["hypothesis_id"], {
            "candidate_ids": set(), "occurrence_ids": set()
        })
        bucket["candidate_ids"].add(row["candidate_id"])
        bucket["occurrence_ids"].update(row["occurrence_ids"])
        candidate_occurrences.setdefault(row["candidate_id"], set()).update(row["occurrence_ids"])
    projection = {
        hid: {"candidate_ids": sorted(value["candidate_ids"]),
              "occurrence_ids": sorted(value["occurrence_ids"])}
        for hid, value in sorted(projection.items())
    }
    assigned = {oid for value in projection.values() for oid in value["occurrence_ids"]}
    unassigned_occurrences = sorted(
        row["occurrence_id"] for row in occurrence_rows if row["occurrence_id"] not in assigned
    )
    unassigned_candidates = sorted({
        row["candidate_id"] for row in occurrence_rows
        if row["candidate_id"] not in candidate_occurrences
    })
    accepted_link_ids = {
        row["association_id"] for row in rows if row["lifecycle_state"] == "ACCEPTED"
    }
    unresolved_link_ids = {
        conflict["link_id"] for conflict in ledger["conflicts"]
        if conflict["status"] == "UNRESOLVED"
    }
    result = dict(base)
    result.update({
        "associations": sorted(rows, key=lambda row: row["association_id"]),
        "semantic_hypothesis_projection": projection,
        "unassigned_candidate_ids": unassigned_candidates,
        "unassigned_occurrence_ids": unassigned_occurrences,
        "review_ledger": ledger,
        "invariants": {
            "review_chain_invariants_hold": all(ledger["invariants"].values()),
            "unresolved_conflicts_do_not_enter_semantic_projection": not bool(
                accepted_link_ids.intersection(unresolved_link_ids)
            ),
            "semantic_projection_uses_only_effective_accepted_assignments": all(
                row["lifecycle_state"] == "ACCEPTED"
                for row in rows
                if row["association_id"] in accepted_link_ids
            ),
            "identity_associations_add_no_independent_evidence": True,
        },
        "review_policy": {
            "engine": "NCA-SEG11-REVISION-CHAINED-ADJUDICATION-02",
            "unresolved_conflict_changes_no_identity_state": True,
            "only_explicit_conflict_resolution_changes_effective_state": True,
            "majority_rule": False,
            "last_write_wins": False,
        },
        "totals": {
            **base["totals"],
            "accepted_association_count": len(accepted),
            "hypothesis_count": len(projection),
            "unassigned_candidate_count": len(unassigned_candidates),
            "unassigned_occurrence_count": len(unassigned_occurrences),
            "submission_count": ledger["totals"]["submission_count"],
            "unresolved_conflict_count": ledger["totals"]["unresolved_conflict_count"],
            "resolved_conflict_count": ledger["totals"]["resolved_conflict_count"],
            "independent_evidence_counted_by_this_module": 0,
        },
    })
    return result


def audit_hypothesis_identity(occurrences, associations, lifecycle_events=()):
    """Audit explicit occurrence↔hypothesis links without inferring identity.

    Association rows: association_id, candidate_id, hypothesis_id, occurrence_ids.
    The occurrence_ids list is explicit so one surface family can carry distinct
    hypotheses in different contexts without pooling all occurrences together.
    """
    occurrence_rows = [dict(row) for row in occurrences]
    candidate_ids = set()
    occurrence_ids = set()
    occurrence_candidate = {}
    for row in occurrence_rows:
        for field in ("occurrence_id", "candidate_id"):
            if not isinstance(row.get(field), str) or not row[field]:
                raise HypothesisIdentityError(f"occurrence {field} must be non-empty")
        if row["occurrence_id"] in occurrence_ids:
            raise HypothesisIdentityError("duplicate occurrence_id")
        occurrence_ids.add(row["occurrence_id"])
        occurrence_candidate[row["occurrence_id"]] = row["candidate_id"]
        candidate_ids.add(row["candidate_id"])

    rows = []
    association_ids = set()
    pairs = set()
    occurrence_hypothesis_pairs = set()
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
        assigned = row.get("occurrence_ids")
        if not isinstance(assigned, list) or not assigned:
            raise HypothesisIdentityError("association occurrence_ids must be a non-empty explicit list")
        if any(not isinstance(oid, str) or oid not in occurrence_ids for oid in assigned):
            raise HypothesisIdentityError("association references unknown occurrence_id")
        if len(set(assigned)) != len(assigned):
            raise HypothesisIdentityError("duplicate occurrence_id in association")
        if any(occurrence_candidate[oid] != cid for oid in assigned):
            raise HypothesisIdentityError("association occurrence does not belong to candidate_id")
        pair = (cid, hid, tuple(sorted(assigned)))
        if pair in pairs:
            raise HypothesisIdentityError("duplicate candidate-hypothesis-occurrence association")
        assignment_pairs = {(oid, hid) for oid in assigned}
        if occurrence_hypothesis_pairs.intersection(assignment_pairs):
            raise HypothesisIdentityError("duplicate occurrence-hypothesis assignment")
        association_ids.add(aid)
        pairs.add(pair)
        occurrence_hypothesis_pairs.update(assignment_pairs)
        row["occurrence_ids"] = sorted(assigned)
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
    accepted_occurrences_by_candidate = {}
    for row in accepted:
        bucket = semantic.setdefault(row["hypothesis_id"], {
            "candidate_ids": set(), "occurrence_ids": set()
        })
        bucket["candidate_ids"].add(row["candidate_id"])
        bucket["occurrence_ids"].update(row["occurrence_ids"])
        accepted_occurrences_by_candidate.setdefault(row["candidate_id"], set()).update(row["occurrence_ids"])
    semantic = {
        hid: {
            "candidate_ids": sorted(bucket["candidate_ids"]),
            "occurrence_ids": sorted(bucket["occurrence_ids"]),
        }
        for hid, bucket in sorted(semantic.items())
    }
    unassigned_occurrences = sorted(
        oid for oid in occurrence_ids
        if not any(oid in row["occurrence_ids"] for row in accepted)
    )
    unassigned_candidates = sorted(
        cid for cid in candidate_ids if not accepted_occurrences_by_candidate.get(cid)
    )
    return {
        "schema": SCHEMA,
        "candidate_identity_semantics": "SURFACE_FAMILY_KEY_ONLY",
        "hypothesis_identity_semantics": "EXPLICIT_ID_ONLY_NEVER_DERIVED_FROM_SURFACE",
        "association_scope": "EXPLICIT_OCCURRENCE_IDS_WITHIN_CANDIDATE_SURFACE_FAMILY",
        "associations": sorted(rows, key=lambda row: row["association_id"]),
        "semantic_hypothesis_projection": semantic,
        "unassigned_candidate_ids": unassigned_candidates,
        "unassigned_occurrence_ids": unassigned_occurrences,
        "totals": {
            "occurrence_count": len(occurrence_rows),
            "candidate_count": len(candidate_ids),
            "association_count": len(rows),
            "accepted_association_count": len(accepted),
            "hypothesis_count": len(semantic),
            "unassigned_candidate_count": len(unassigned_candidates),
            "unassigned_occurrence_count": len(unassigned_occurrences),
            "independent_evidence_counted_by_this_module": 0,
        },
        "invariants": {
            "surface_equality_does_not_create_associations": True,
            "only_explicitly_accepted_occurrence_assignments_enter_semantic_projection": True,
            "occurrence_rows_and_provenance_are_not_mutated": True,
            "identity_associations_are_not_independent_evidence": True,
            "many_to_many_candidate_hypothesis_association_supported": True,
        },
        "claim_boundary": "EXPLICIT_OCCURRENCE_LEVEL_HYPOTHESIS_IDENTITY_ADJUDICATION_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
