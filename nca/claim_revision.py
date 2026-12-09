"""Evidence-triggered claim revision with an explicit, replaceable policy.

The module records a revision decision; it does not infer truth. Policy output
is candidate knowledge until separately evaluated and adjudicated.
"""
from __future__ import annotations

import copy
import hashlib
import json
from typing import Any, Callable

from nca.evidence_provenance import group_evidence_provenance


class ClaimRevisionError(ValueError):
    pass


ACTIONS = {"MAINTAIN", "REFINE", "SUSPEND", "RETRACT"}
STATUSES = {"CANDIDATE", "UNCERTAIN", "RETRACTED"}


def _text(value: Any, field: str, limit: int = 5000) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ClaimRevisionError(f"{field} must be bounded non-empty text")
    return value


def _digest(value: dict) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def create_initial_claim(*, claim_id: str, proposition: str,
                         scope: str, origin: str = "nca") -> dict:
    """Create revision zero. Its status is always CANDIDATE."""
    _text(claim_id, "claim_id", 200)
    _text(proposition, "proposition")
    _text(scope, "scope", 1000)
    _text(origin, "origin", 200)
    body = {
        "schema_version": 1, "claim_id": claim_id, "revision": 0,
        "previous_revision_digest": None, "proposition": proposition,
        "scope": scope, "status": "CANDIDATE", "action": "INITIAL",
        "rationale": "Initial candidate; not yet adjudicated.",
        "evidence_refs": [], "provenance": None,
        "policy": {"id": origin, "version": "1"},
    }
    return {**body, "revision_digest": _digest(body)}


def _validate_revision_evidence(items: list[dict]) -> list[dict]:
    if not isinstance(items, list) or not items:
        raise ClaimRevisionError("new evidence must be a non-empty list")
    lineage = []
    allowed = {"evidence_id", "provenance_root", "derived_from",
               "source_id", "source_text", "source_sha256",
               "excerpt_start", "excerpt_end", "excerpt"}
    for index, item in enumerate(items):
        if not isinstance(item, dict) or not set(item).issubset(allowed):
            raise ClaimRevisionError(f"evidence[{index}] has invalid fields")
        required = {"evidence_id", "provenance_root", "derived_from"}
        if not required.issubset(item):
            raise ClaimRevisionError(f"evidence[{index}] is missing provenance fields")
        source_fields = {"source_id", "source_text", "source_sha256",
                         "excerpt_start", "excerpt_end", "excerpt"}
        present = source_fields.intersection(item)
        if present and present != source_fields:
            raise ClaimRevisionError(f"evidence[{index}] source binding is incomplete")
        if present:
            _text(item["source_id"], f"evidence[{index}].source_id", 500)
            source_text = _text(item["source_text"], f"evidence[{index}].source_text", 2000000)
            excerpt = _text(item["excerpt"], f"evidence[{index}].excerpt", 100000)
            start, end = item["excerpt_start"], item["excerpt_end"]
            if type(start) is not int or type(end) is not int or start < 0 or end <= start or end > len(source_text):
                raise ClaimRevisionError(f"evidence[{index}] has invalid source offsets")
            if source_text[start:end] != excerpt:
                raise ClaimRevisionError(f"evidence[{index}] excerpt does not match source text")
            digest = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
            if item["source_sha256"] != digest:
                raise ClaimRevisionError(f"evidence[{index}] source digest mismatch")
            if item["provenance_root"] != item["source_id"]:
                raise ClaimRevisionError(f"evidence[{index}] provenance root must identify its source")
        lineage.append({key: item[key] for key in required})
    return lineage


def revise_claim(*, previous: dict, new_evidence: list[dict],
                 policy: Callable[[dict, list, dict], dict],
                 policy_id: str, policy_version: str) -> dict:
    """Append one policy-mediated revision without mutating the prior revision.

    Evidence rows require evidence_id, provenance_root, and derived_from.
    The injected policy returns exactly action, proposition, rationale,
    evidence_refs. Distinct provenance groups are never called independent.
    """
    if not isinstance(previous, dict):
        raise ClaimRevisionError("previous revision must be an object")
    required_previous = {
        "schema_version", "claim_id", "revision", "previous_revision_digest",
        "proposition", "scope", "status", "action", "rationale",
        "evidence_refs", "provenance", "policy", "revision_digest",
    }
    if set(previous) != required_previous:
        raise ClaimRevisionError("previous revision has invalid fields")
    if type(previous["schema_version"]) is not int or previous["schema_version"] != 1:
        raise ClaimRevisionError("unsupported previous revision schema")
    if type(previous["revision"]) is not int or previous["revision"] < 0:
        raise ClaimRevisionError("previous revision number is invalid")
    body = {key: value for key, value in previous.items() if key != "revision_digest"}
    if previous["revision_digest"] != _digest(body):
        raise ClaimRevisionError("previous revision digest mismatch")
    _text(previous["claim_id"], "claim_id", 200)
    _text(previous["proposition"], "proposition")
    _text(previous["scope"], "scope", 1000)
    if previous["status"] not in STATUSES:
        raise ClaimRevisionError("unsupported previous status")
    if previous["status"] == "RETRACTED":
        raise ClaimRevisionError("retracted claims cannot be revised; create a new claim")
    lineage = _validate_revision_evidence(new_evidence)
    if not callable(policy):
        raise ClaimRevisionError("an explicit revision policy is required")
    _text(policy_id, "policy_id", 200)
    _text(policy_version, "policy_version", 100)

    provenance = group_evidence_provenance(lineage)
    evidence_ids = [row["evidence_id"] for row in lineage]
    raw = policy(copy.deepcopy(previous), copy.deepcopy(new_evidence),
                 copy.deepcopy(provenance))
    if not isinstance(raw, dict) or set(raw) != {
        "action", "proposition", "rationale", "evidence_refs"
    }:
        raise ClaimRevisionError("revision policy returned an invalid decision shape")
    action = raw["action"]
    if action not in ACTIONS:
        raise ClaimRevisionError("unsupported revision action")
    rationale = _text(raw["rationale"], "rationale")
    refs = raw["evidence_refs"]
    if not isinstance(refs, list) or not refs or any(
        not isinstance(item, str) or item not in evidence_ids for item in refs
    ) or len(refs) != len(set(refs)):
        raise ClaimRevisionError("evidence_refs must uniquely reference supplied evidence")
    proposition = raw["proposition"]
    if action in {"MAINTAIN", "SUSPEND", "RETRACT"}:
        if proposition != previous["proposition"]:
            raise ClaimRevisionError(f"{action} must preserve the existing proposition")
    else:
        _text(proposition, "proposition")
        if proposition == previous["proposition"]:
            raise ClaimRevisionError("REFINE must change the proposition")

    status = {
        "MAINTAIN": previous["status"],
        "REFINE": "CANDIDATE",
        "SUSPEND": "UNCERTAIN",
        "RETRACT": "RETRACTED",
    }[action]
    next_body = {
        "schema_version": 1,
        "claim_id": previous["claim_id"],
        "revision": previous["revision"] + 1,
        "previous_revision_digest": previous["revision_digest"],
        "proposition": proposition,
        "scope": previous["scope"],
        "status": status,
        "action": action,
        "rationale": rationale,
        "evidence_refs": list(refs),
        "provenance": provenance,
        "policy": {"id": policy_id, "version": policy_version},
    }
    return {**next_body, "revision_digest": _digest(next_body)}
