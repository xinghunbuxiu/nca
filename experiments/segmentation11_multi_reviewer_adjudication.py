"""Deterministic multi-reviewer disagreement ledger for SEG-11 adjudication."""
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json

PROPOSABLE = {"ACCEPTED", "REJECTED", "RETRACTED", "SUPERSEDED"}

def _time(value):
    if not isinstance(value, str) or not value:
        raise ValueError("timestamp required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("timestamp must be valid ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include timezone")
    return parsed.astimezone(timezone.utc)

def _conflict_id(link_id, revision, submission_ids):
    payload = json.dumps([link_id, revision, sorted(submission_ids)], separators=(",", ":"), ensure_ascii=False)
    return "conflict-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]

def audit_multi_reviewer_adjudication(initial_links, submissions, resolutions=()):
    """Keep submissions immutable; only an explicit conflict resolution changes effective state."""
    links = {}
    for raw in initial_links:
        x = dict(raw)
        if not all(isinstance(x.get(k), str) and x[k] for k in ("link_id", "state")):
            raise ValueError("initial link requires link_id and state")
        if x["link_id"] in links or type(x.get("revision")) is not int or x["revision"] < 0:
            raise ValueError("duplicate link or invalid revision")
        links[x["link_id"]] = {"state": x["state"], "revision": x["revision"]}
    rows, ids, reviewer_keys = [], set(), set()
    groups = defaultdict(list)
    for raw in submissions:
        s = dict(raw)
        required = ("submission_id", "link_id", "expected_revision", "reviewer_id", "submitted_at", "proposed_state", "rationale", "evidence_refs")
        if any(k not in s for k in required):
            raise ValueError("submission missing required audit field")
        if any(not isinstance(s[k], str) or not s[k] for k in required if k != "expected_revision" and k != "evidence_refs"):
            raise ValueError("submission audit fields must be non-empty strings")
        if type(s["expected_revision"]) is not int or s["expected_revision"] < 0:
            raise ValueError("invalid expected_revision")
        if s["proposed_state"] not in PROPOSABLE:
            raise ValueError("invalid proposed_state")
        if not isinstance(s["evidence_refs"], list) or any(not isinstance(v, str) or not v for v in s["evidence_refs"]):
            raise ValueError("evidence_refs must be non-empty strings")
        stamp = _time(s["submitted_at"])
        if s["submission_id"] in ids:
            raise ValueError("duplicate submission_id")
        if s["link_id"] not in links:
            raise ValueError("unknown link")
        if s["expected_revision"] != links[s["link_id"]]["revision"]:
            raise ValueError("submission revision does not match initial link revision")
        rk = (s["link_id"], s["expected_revision"], s["reviewer_id"])
        if rk in reviewer_keys:
            raise ValueError("reviewer may submit only once per link revision")
        reviewer_keys.add(rk); ids.add(s["submission_id"])
        s["_sort_time"] = stamp.isoformat()
        rows.append(s)
        groups[(s["link_id"], s["expected_revision"])].append(s)
    conflicts = []
    for (link_id, revision), group in sorted(groups.items()):
        targets = sorted({s["proposed_state"] for s in group})
        if len(targets) > 1:
            sids = sorted(s["submission_id"] for s in group)
            conflicts.append({
                "conflict_id": _conflict_id(link_id, revision, sids),
                "link_id": link_id, "expected_revision": revision,
                "submission_ids": sids, "proposed_states": targets,
                "status": "UNRESOLVED"
            })
    conflict_by_id = {c["conflict_id"]: c for c in conflicts}
    resolution_ids, resolved = set(), {}
    resolution_rows = []
    for raw in resolutions:
        r = dict(raw)
        required = ("resolution_id", "conflict_id", "adjudicator_id", "resolved_at", "expected_revision", "selected_state", "rationale", "evidence_refs", "submission_ids")
        if any(k not in r for k in required):
            raise ValueError("resolution missing required audit field")
        if any(not isinstance(r[k], str) or not r[k] for k in required if k not in ("expected_revision", "evidence_refs", "submission_ids")):
            raise ValueError("resolution audit fields must be non-empty strings")
        stamp = _time(r["resolved_at"])
        if r["resolution_id"] in resolution_ids:
            raise ValueError("duplicate resolution_id")
        resolution_ids.add(r["resolution_id"])
        c = conflict_by_id.get(r["conflict_id"])
        if c is None:
            raise ValueError("resolution references unknown conflict")
        if type(r["expected_revision"]) is not int or r["expected_revision"] < 0:
            raise ValueError("invalid resolution expected_revision")
        if r["expected_revision"] != c["expected_revision"] or r["expected_revision"] != links[c["link_id"]]["revision"]:
            raise ValueError("resolution revision mismatch")
        if sorted(r["submission_ids"]) != c["submission_ids"]:
            raise ValueError("resolution must reference every conflicting submission exactly")
        if r["selected_state"] not in c["proposed_states"]:
            raise ValueError("selected_state must be one of the submitted positions")
        if not isinstance(r["evidence_refs"], list) or any(not isinstance(v, str) or not v for v in r["evidence_refs"]):
            raise ValueError("resolution evidence_refs must be non-empty strings")
        if r["conflict_id"] in resolved:
            raise ValueError("conflict already resolved")
        if stamp < max(_time(s["submitted_at"]) for s in groups[(c["link_id"], c["expected_revision"])]):
            raise ValueError("resolution predates a conflicting submission")
        resolved[r["conflict_id"]] = r
        resolution_rows.append(r)
    effective = {k: dict(v) for k, v in links.items()}
    for cid, r in resolved.items():
        c = conflict_by_id[cid]; lid = c["link_id"]
        effective[lid] = {"state": r["selected_state"], "revision": effective[lid]["revision"] + 1}
        c["status"] = "RESOLVED"
        c["resolution_id"] = r["resolution_id"]
    for s in rows:
        s.pop("_sort_time", None)
    rows.sort(key=lambda s: (s["link_id"], s["expected_revision"], s["reviewer_id"], s["submission_id"]))
    resolution_rows.sort(key=lambda r: r["resolution_id"])
    conflicts.sort(key=lambda c: (c["link_id"], c["expected_revision"], c["conflict_id"]))
    return {
        "schema": "NCA-SEG11-MULTI-REVIEWER-ADJUDICATION-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "submissions": rows, "conflicts": conflicts, "resolutions": resolution_rows,
        "effective_links": {k: effective[k] for k in sorted(effective)},
        "totals": {"submission_count": len(rows), "conflict_count": len(conflicts),
                   "unresolved_conflict_count": sum(c["status"] == "UNRESOLVED" for c in conflicts),
                   "resolved_conflict_count": sum(c["status"] == "RESOLVED" for c in conflicts)},
        "invariants": {
            "all_submissions_preserved": len(rows) == len(ids),
            "conflicting_submissions_are_not_last_write_wins": all(
                effective[c["link_id"]]["revision"] == links[c["link_id"]]["revision"]
                for c in conflicts if c["status"] == "UNRESOLVED"),
            "resolution_references_complete_conflict": all(
                c["status"] != "RESOLVED" or
                sorted(next(r["submission_ids"] for r in resolution_rows if r["resolution_id"] == c["resolution_id"])) == c["submission_ids"]
                for c in conflicts),
            "effective_state_changes_only_after_explicit_resolution": all(
                effective[k]["revision"] == links[k]["revision"] + sum(1 for c in conflicts if c["link_id"] == k and c["status"] == "RESOLVED")
                for k in links)
        },
        "policy": {"append_only_submissions": True, "last_write_wins": False,
                   "majority_rule": False, "automatic_tie_break": False,
                   "explicit_resolution_required": True},
        "claim_boundary": "REVIEW_CONFLICT_PRESERVATION_AND_EXPLICIT_RESOLUTION_ONLY_NOT_LINGUISTIC_VALIDITY"
    }
