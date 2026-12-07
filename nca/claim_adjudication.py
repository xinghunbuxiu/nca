"""Evidence assessment and claim adjudication with explicitly injected evaluators.

Scores and verdicts are evaluator outputs, not calibrated probabilities or facts.
Provenance grouping is diagnostic and never establishes independence.
"""
from __future__ import annotations

import copy
from typing import Any, Callable

from nca.evidence_provenance import group_evidence_provenance


class ClaimAdjudicationError(ValueError):
    pass


VERDICTS = {"ACCEPTED", "REJECTED", "UNCERTAIN", "NEEDS_MORE_EVIDENCE"}
ASSESSMENT_FIELDS = {
    "assessment_id", "evidence_id", "quality", "relevance",
    "limitations", "contradictions", "missing_information", "rationale",
}


def _text(value: Any, field: str, limit: int = 5000) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ClaimAdjudicationError(f"{field} must be non-blank bounded text")
    return value


def _score(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise ClaimAdjudicationError(f"{field} must be a number in [0, 1]")
    return float(value)


def assess_evidence(*, claim: dict[str, Any], evidence: list[dict[str, Any]],
                    evaluator: Callable[[dict, dict], dict],
                    evaluator_id: str, evaluator_version: str) -> list[dict]:
    """Assess each evidence item using an injected evaluator; no built-in scoring policy."""
    if not isinstance(claim, dict) or not claim:
        raise ClaimAdjudicationError("claim must be a non-empty object")
    if not isinstance(evidence, list) or not evidence:
        raise ClaimAdjudicationError("evidence must be a non-empty list")
    if not callable(evaluator):
        raise ClaimAdjudicationError("an explicit evidence evaluator is required")
    _text(evaluator_id, "evaluator_id", 200)
    _text(evaluator_version, "evaluator_version", 100)
    ids = [item.get("evidence_id") if isinstance(item, dict) else None for item in evidence]
    if any(not isinstance(item, str) or not item.strip() for item in ids):
        raise ClaimAdjudicationError("every evidence item requires evidence_id")
    if len(ids) != len(set(ids)):
        raise ClaimAdjudicationError("duplicate evidence_id")
    results = []
    for item in evidence:
        raw = evaluator(copy.deepcopy(claim), copy.deepcopy(item))
        if not isinstance(raw, dict) or set(raw) != ASSESSMENT_FIELDS:
            raise ClaimAdjudicationError("evaluator returned an invalid assessment shape")
        if raw["evidence_id"] != item["evidence_id"]:
            raise ClaimAdjudicationError("assessment evidence_id does not match input")
        for key in ("assessment_id", "rationale"):
            _text(raw[key], key)
        for key in ("quality", "relevance"):
            _score(raw[key], key)
        for key in ("limitations", "contradictions", "missing_information"):
            value = raw[key]
            if not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value):
                raise ClaimAdjudicationError(f"{key} must be an array of non-blank strings")
            if len(value) != len(set(value)):
                raise ClaimAdjudicationError(f"{key} contains duplicates")
        results.append({**copy.deepcopy(raw), "evaluator_id": evaluator_id,
                        "evaluator_version": evaluator_version})
    return results


def adjudicate_claim(*, claim: dict[str, Any], evidence: list[dict[str, Any]],
                     assessments: list[dict[str, Any]],
                     adjudicator: Callable[[dict, list, dict], dict],
                     policy_id: str, policy_version: str) -> dict:
    """Return a provenance-aware decision supplied by an injected adjudication policy."""
    if not isinstance(claim, dict) or not claim:
        raise ClaimAdjudicationError("claim must be a non-empty object")
    if not isinstance(evidence, list) or not evidence or not isinstance(assessments, list):
        raise ClaimAdjudicationError("evidence and assessments are required")
    if not callable(adjudicator):
        raise ClaimAdjudicationError("an explicit adjudicator policy is required")
    _text(policy_id, "policy_id", 200)
    _text(policy_version, "policy_version", 100)
    evidence_by_id = {item["evidence_id"]: item for item in evidence}
    if len(evidence_by_id) != len(evidence):
        raise ClaimAdjudicationError("duplicate evidence_id")
    assessment_by_id = {}
    for row in assessments:
        if not isinstance(row, dict) or row.get("evidence_id") not in evidence_by_id:
            raise ClaimAdjudicationError("assessment references unknown evidence")
        if row["evidence_id"] in assessment_by_id:
            raise ClaimAdjudicationError("duplicate assessment for evidence")
        assessment_by_id[row["evidence_id"]] = row
    if set(assessment_by_id) != set(evidence_by_id):
        raise ClaimAdjudicationError("every evidence item must have exactly one assessment")
    provenance = group_evidence_provenance([
        {"evidence_id": item["evidence_id"],
         "provenance_root": item["provenance_root"],
         "derived_from": item["derived_from"]}
        for item in evidence
    ])
    raw = adjudicator(copy.deepcopy(claim),
                      copy.deepcopy(list(assessments)),
                      copy.deepcopy(provenance))
    required = {"verdict", "rationale", "evidence_refs", "missing_information"}
    if not isinstance(raw, dict) or set(raw) != required:
        raise ClaimAdjudicationError("adjudicator returned an invalid decision shape")
    if raw["verdict"] not in VERDICTS:
        raise ClaimAdjudicationError("unsupported adjudication verdict")
    _text(raw["rationale"], "rationale")
    refs = raw["evidence_refs"]
    if not isinstance(refs, list) or any(not isinstance(x, str) for x in refs):
        raise ClaimAdjudicationError("evidence_refs must be an array of IDs")
    if len(refs) != len(set(refs)) or any(x not in evidence_by_id for x in refs):
        raise ClaimAdjudicationError("evidence_refs contain duplicates or unknown IDs")
    missing = raw["missing_information"]
    if not isinstance(missing, list) or any(not isinstance(x, str) or not x.strip() for x in missing):
        raise ClaimAdjudicationError("missing_information must be an array of non-blank strings")
    if len(missing) != len(set(missing)):
        raise ClaimAdjudicationError("missing_information contains duplicates")
    if raw["verdict"] in {"ACCEPTED", "REJECTED"} and not refs:
        raise ClaimAdjudicationError("accepted/rejected decisions require evidence references")
    if raw["verdict"] == "NEEDS_MORE_EVIDENCE" and not missing:
        raise ClaimAdjudicationError("NEEDS_MORE_EVIDENCE requires missing_information")
    return {
        "claim": copy.deepcopy(claim),
        "verdict": raw["verdict"],
        "rationale": raw["rationale"],
        "evidence_refs": list(refs),
        "missing_information": list(missing),
        "assessments": copy.deepcopy(assessments),
        "provenance": provenance,
        "distinct_groups_are_proven_independent": False,
        "policy": {"id": policy_id, "version": policy_version},
        "limitations": [
            "Evaluator scores are not calibrated probabilities unless separately calibrated.",
            "Declared provenance groups do not prove independence between distinct groups.",
            "The verdict is a policy output, not a cryptographic or empirical truth certificate.",
        ],
    }
