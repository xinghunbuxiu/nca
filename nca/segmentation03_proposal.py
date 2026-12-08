"""Public learner proposal contract for SEGMENTATION-03.

The validator checks provenance and structural integrity only. It does not decide
whether a proposed expression is linguistically correct.
"""
from __future__ import annotations

import hashlib
import json
from typing import Mapping

from nca.segmentation03_hypotheses import CandidateHypothesisStore


SCHEMA_VERSION = 1
EVIDENCE_KINDS = {"RECURRENCE", "CONTEXT", "CONTRAST", "OTHER"}
MAX_CANDIDATES = 10_000
MAX_OCCURRENCES = 100_000
MAX_EVIDENCE = 100_000


def public_observation_digest(observations: Mapping[str, str]) -> str:
    """Stable digest binding a proposal to the exact public input corpus."""
    if not isinstance(observations, Mapping) or not observations:
        raise ValueError("observations must be a non-empty mapping")
    rows = []
    for observation_id, text in observations.items():
        if not isinstance(observation_id, str) or not observation_id:
            raise ValueError("observation IDs must be non-empty strings")
        if not isinstance(text, str) or not text:
            raise ValueError("observation text must be non-empty strings")
        rows.append({"observation_id": observation_id, "text": text})
    rows.sort(key=lambda row: row["observation_id"])
    encoded = json.dumps(rows, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_candidate_proposal(
    observations: Mapping[str, str],
    proposal: dict,
    expected_input_digest: str | None = None,
) -> dict:
    """Validate a learner-authored proposal; empty candidates/evidence are legal."""
    digest = public_observation_digest(observations)
    if expected_input_digest is not None and digest != expected_input_digest:
        raise ValueError("public input digest mismatch")
    if not isinstance(proposal, dict) or set(proposal) != {
        "schema_version", "input_digest", "learner_id", "run_id",
        "candidates", "evidence",
    }:
        raise ValueError("invalid proposal top-level schema")
    if type(proposal["schema_version"]) is not int or proposal["schema_version"] != SCHEMA_VERSION:
        raise ValueError("unsupported proposal schema_version")
    if proposal["input_digest"] != digest:
        raise ValueError("proposal input_digest does not match public observations")
    for field in ("learner_id", "run_id"):
        if not isinstance(proposal[field], str) or not proposal[field].strip():
            raise ValueError(f"{field} must be a non-empty string")
    candidates = proposal["candidates"]
    evidence = proposal["evidence"]
    if not isinstance(candidates, list) or len(candidates) > MAX_CANDIDATES:
        raise ValueError("candidates must be a bounded list")
    if not isinstance(evidence, list) or len(evidence) > MAX_EVIDENCE:
        raise ValueError("evidence must be a bounded list")

    evidence_by_id = {}
    for row in evidence:
        if not isinstance(row, dict) or set(row) != {
            "evidence_id", "kind", "observation_id", "start", "end",
        }:
            raise ValueError("invalid evidence record schema")
        evidence_id = row["evidence_id"]
        if not isinstance(evidence_id, str) or not evidence_id.strip() or evidence_id in evidence_by_id:
            raise ValueError("evidence IDs must be non-empty and unique")
        if row["kind"] not in EVIDENCE_KINDS:
            raise ValueError("unsupported evidence kind")
        oid = row["observation_id"]
        if oid not in observations:
            raise ValueError("evidence references unknown observation")
        text = observations[oid]
        start, end = row["start"], row["end"]
        if (type(start) is not int or type(end) is not int or start < 0
                or end <= start or end > len(text)):
            raise ValueError("evidence span is out of range")
        evidence_by_id[evidence_id] = dict(row)

    normalized_candidates = []
    candidate_ids = set()
    registered_occurrences = set()
    total_occurrences = 0
    for candidate in candidates:
        if not isinstance(candidate, dict) or set(candidate) != {
            "candidate_id", "surface", "occurrences",
        }:
            raise ValueError("invalid candidate record schema")
        candidate_id = candidate["candidate_id"]
        surface = candidate["surface"]
        rows = candidate["occurrences"]
        if not isinstance(candidate_id, str) or not candidate_id.strip() or candidate_id in candidate_ids:
            raise ValueError("candidate IDs must be non-empty and unique")
        if not isinstance(surface, str) or not surface:
            raise ValueError("candidate surface must be non-empty")
        if not isinstance(rows, list) or not rows:
            raise ValueError("each candidate must contain at least one occurrence")
        candidate_ids.add(candidate_id)
        normalized_rows = []
        for occurrence in rows:
            total_occurrences += 1
            if total_occurrences > MAX_OCCURRENCES:
                raise ValueError("too many candidate occurrences")
            if not isinstance(occurrence, dict) or set(occurrence) != {
                "observation_id", "start", "end", "evidence_ids",
            }:
                raise ValueError("invalid candidate occurrence schema")
            oid = occurrence["observation_id"]
            if oid not in observations:
                raise ValueError("candidate occurrence references unknown observation")
            start, end = occurrence["start"], occurrence["end"]
            text = observations[oid]
            if (type(start) is not int or type(end) is not int or start < 0
                    or end <= start or end > len(text)):
                raise ValueError("candidate occurrence span is out of range")
            if text[start:end] != surface:
                raise ValueError("candidate surface does not match public source span")
            occurrence_key = (oid, start, end)
            if occurrence_key in registered_occurrences:
                raise ValueError("duplicate candidate occurrence across proposal")
            registered_occurrences.add(occurrence_key)
            evidence_ids = occurrence["evidence_ids"]
            if (not isinstance(evidence_ids, list) or not evidence_ids
                    or any(not isinstance(x, str) or x not in evidence_by_id for x in evidence_ids)
                    or len(evidence_ids) != len(set(evidence_ids))):
                raise ValueError("each occurrence must reference unique existing evidence IDs")
            normalized_rows.append({
                "observation_id": oid, "start": start, "end": end,
                "evidence_ids": list(evidence_ids),
            })
        normalized_candidates.append({
            "candidate_id": candidate_id, "surface": surface,
            "occurrences": normalized_rows,
        })

    return {
        "schema_version": SCHEMA_VERSION,
        "input_digest": digest,
        "learner_id": proposal["learner_id"],
        "run_id": proposal["run_id"],
        "candidates": normalized_candidates,
        "evidence": [dict(row) for row in evidence],
        "candidate_count": len(normalized_candidates),
        "occurrence_count": total_occurrences,
        "evidence_count": len(evidence),
        "is_empty_proposal": len(normalized_candidates) == 0,
    }


def ingest_validated_proposal(
    store: CandidateHypothesisStore,
    validated_proposal: dict,
) -> int:
    """Append validated occurrences to the store; return inserted occurrence count."""
    if not isinstance(store, CandidateHypothesisStore):
        raise ValueError("store must be CandidateHypothesisStore")
    inserted = 0
    for candidate in validated_proposal["candidates"]:
        for occurrence in candidate["occurrences"]:
            store.add_occurrence(
                candidate["candidate_id"], occurrence["observation_id"],
                occurrence["start"], occurrence["end"],
                occurrence["evidence_ids"],
            )
            inserted += 1
    return inserted
