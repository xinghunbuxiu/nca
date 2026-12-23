"""Occurrence-scoped competition signals between explicitly accepted hypotheses.

Span overlap is reported as a structural relation only. It does not reject,
rank, merge, or select hypotheses and does not add independent evidence.
"""
from __future__ import annotations

from collections import defaultdict

SCHEMA = "NCA-SEG11-HYPOTHESIS-COMPETITION-01"


def _span_relation(left, right):
    a, b = left["start"], left["end"]
    c, d = right["start"], right["end"]
    if a == c and b == d:
        return "EQUAL"
    if a <= c and b >= d:
        return "CONTAINS"
    if c <= a and d >= b:
        return "CONTAINED_BY"
    if max(a, c) < min(b, d):
        return "PARTIAL_OVERLAP"
    return None


def audit_hypothesis_competition(occurrences, identity_audit):
    """Report cross-hypothesis overlap using accepted explicit assignments only."""
    if not isinstance(identity_audit, dict) or identity_audit.get("schema") != "NCA-SEG11-HYPOTHESIS-IDENTITY-01":
        raise ValueError("unsupported hypothesis identity audit")
    rows = [dict(row) for row in occurrences]
    occurrence_by_id = {}
    for row in rows:
        oid = row.get("occurrence_id")
        if not isinstance(oid, str) or not oid or oid in occurrence_by_id:
            raise ValueError("occurrence IDs must be unique and non-empty")
        obs, snapshot = row.get("observation_id"), row.get("source_text_snapshot")
        start, end = row.get("start"), row.get("end")
        if not isinstance(obs, str) or not obs or not isinstance(snapshot, str):
            raise ValueError("occurrence observation and exact source snapshot are required")
        if type(start) is not int or type(end) is not int or start < 0 or end <= start or end > len(snapshot):
            raise ValueError("invalid Unicode code-point half-open occurrence span")
        if row.get("surface") != snapshot[start:end]:
            raise ValueError("occurrence surface does not match exact source offsets")
        occurrence_by_id[oid] = row

    accepted = {}
    association_ids = set()
    for association in identity_audit.get("associations", []):
        aid = association.get("association_id")
        if not isinstance(aid, str) or not aid or aid in association_ids:
            raise ValueError("identity association IDs must be unique and non-empty")
        association_ids.add(aid)
        if association.get("lifecycle_state") != "ACCEPTED":
            continue
        hid = association.get("hypothesis_id")
        assigned = association.get("occurrence_ids")
        if not isinstance(hid, str) or not hid or not isinstance(assigned, list) or not assigned:
            raise ValueError("accepted identity association is malformed")
        if len(set(assigned)) != len(assigned):
            raise ValueError("accepted identity association contains duplicate occurrence assignments")
        bucket = accepted.setdefault(hid, {"candidate_ids": set(), "occurrence_ids": set()})
        bucket["candidate_ids"].add(association.get("candidate_id"))
        for oid in assigned:
            occurrence = occurrence_by_id.get(oid)
            if occurrence is None or occurrence.get("candidate_id") != association.get("candidate_id"):
                raise ValueError("accepted identity assignment references unknown or mismatched occurrence")
            bucket["occurrence_ids"].add(oid)

    expected_projection = {
        hid: {"candidate_ids": sorted(value["candidate_ids"]),
              "occurrence_ids": sorted(value["occurrence_ids"])}
        for hid, value in sorted(accepted.items())
    }
    if identity_audit.get("semantic_hypothesis_projection") != expected_projection:
        raise ValueError("semantic hypothesis projection does not match accepted association rows")

    by_observation = defaultdict(list)
    for hypothesis_id, assignment in accepted.items():
        for oid in sorted(assignment["occurrence_ids"]):
            row = occurrence_by_id[oid]
            by_observation[(row["observation_id"], row["source_text_snapshot"])].append(
                (hypothesis_id, oid, row)
            )

    conflicts = []
    for (observation_id, snapshot), assignments in sorted(by_observation.items()):
        ordered = sorted(assignments, key=lambda item: (
            item[2]["start"], item[2]["end"], item[0], item[1]
        ))
        for index, left in enumerate(ordered):
            for right in ordered[index + 1:]:
                left_hid, left_oid, left_row = left
                right_hid, right_oid, right_row = right
                if left_hid == right_hid:
                    continue
                relation = _span_relation(left_row, right_row)
                if relation is None:
                    continue
                start = max(left_row["start"], right_row["start"])
                end = min(left_row["end"], right_row["end"])
                conflicts.append({
                    "left_hypothesis_id": left_hid,
                    "right_hypothesis_id": right_hid,
                    "left_occurrence_id": left_oid,
                    "right_occurrence_id": right_oid,
                    "observation_id": observation_id,
                    "relation": relation,
                    "left_span": [left_row["start"], left_row["end"]],
                    "right_span": [right_row["start"], right_row["end"]],
                    "intersection_span": [start, end],
                    "intersection_surface": snapshot[start:end],
                    "signal": "CROSS_HYPOTHESIS_SPAN_OVERLAP_NOT_AUTOMATIC_REJECTION",
                })

    conflicts.sort(key=lambda row: (
        row["observation_id"], row["left_hypothesis_id"], row["right_hypothesis_id"],
        row["left_occurrence_id"], row["right_occurrence_id"]
    ))
    return {
        "schema": SCHEMA,
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "accepted_hypothesis_ids": sorted(accepted),
        "competition_signals": conflicts,
        "totals": {
            "accepted_hypothesis_count": len(accepted),
            "assigned_occurrence_count": len({oid for values in accepted.values() for oid in values["occurrence_ids"]}),
            "competition_signal_count": len(conflicts),
            "distinct_competing_hypothesis_pair_count": len({
                tuple(sorted((row["left_hypothesis_id"], row["right_hypothesis_id"])))
                for row in conflicts
            }),
        },
        "invariants": {
            "only_accepted_assignments_are_compared": True,
            "only_same_observation_and_exact_snapshot_are_compared": True,
            "same_hypothesis_assignments_are_not_competition": True,
            "overlap_does_not_reject_or_rank_hypotheses": True,
            "overlap_adds_no_independent_evidence": True,
            "occurrence_provenance_is_not_mutated": True,
        },
        "selection": "NONE_NO_WINNER_NO_PREFERRED_HYPOTHESIS",
        "claim_boundary": "CROSS_HYPOTHESIS_SPAN_COMPETITION_SIGNAL_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
