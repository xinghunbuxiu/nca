"""First deliberately small SEGMENTATION-03 raw-text candidate proposer.

This is a statistical substring proposer, not a tokenizer or semantic learner.
It sees only observation IDs and raw text and preserves overlapping hypotheses.
"""
from __future__ import annotations

import hashlib
from collections import defaultdict
from typing import Mapping

from nca.segmentation03_proposal import public_observation_digest


def _stable_id(prefix: str, value: str) -> str:
    return prefix + "-" + hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


def propose_candidates(
    observations: Mapping[str, str],
    *,
    min_length: int = 1,
    max_length: int = 5,
    min_occurrences: int = 3,
    min_distinct_observations: int = 2,
    min_left_context_diversity: int = 2,
    min_right_context_diversity: int = 2,
    max_candidates: int = 64,
    learner_id: str = "segmentation03-substring-proposer-v1",
    run_id: str = "deterministic-run",
) -> dict:
    """Generate overlapping substring hypotheses from raw public observations."""
    if not observations:
        raise ValueError("observations must be non-empty")
    integer_options = {
        "min_length": min_length, "max_length": max_length,
        "min_occurrences": min_occurrences,
        "min_distinct_observations": min_distinct_observations,
        "min_left_context_diversity": min_left_context_diversity,
        "min_right_context_diversity": min_right_context_diversity,
        "max_candidates": max_candidates,
    }
    if any(type(v) is not int for v in integer_options.values()):
        raise ValueError("candidate proposer options must be integers")
    if (min_length < 1 or max_length < min_length or min_occurrences < 1
            or min_distinct_observations < 1 or min_left_context_diversity < 1
            or min_right_context_diversity < 1 or max_candidates < 0):
        raise ValueError("invalid candidate proposer bounds")

    occurrences = defaultdict(list)
    for oid, text in sorted(observations.items()):
        if not isinstance(oid, str) or not oid or not isinstance(text, str) or not text:
            raise ValueError("observations must map non-empty IDs to non-empty text")
        for start in range(len(text)):
            for length in range(min_length, min(max_length, len(text) - start) + 1):
                end = start + length
                surface = text[start:end]
                left = text[start - 1] if start else "^"
                right = text[end] if end < len(text) else "$"
                occurrences[surface].append((oid, start, end, left, right))

    ranked = []
    for surface, rows in occurrences.items():
        distinct = len({r[0] for r in rows})
        left_diversity = len({r[3] for r in rows})
        right_diversity = len({r[4] for r in rows})
        if (len(rows) < min_occurrences or distinct < min_distinct_observations
                or left_diversity < min_left_context_diversity
                or right_diversity < min_right_context_diversity):
            continue
        # This is a transparent ranking heuristic, not lexical confidence.
        score = distinct * min(left_diversity, right_diversity) + len(rows) * 0.01
        ranked.append((score, surface, rows, left_diversity, right_diversity))
    ranked.sort(key=lambda x: (-x[0], -len(x[1]), x[1]))

    candidates = []
    evidence = []
    for _, surface, rows, _, _ in ranked[:max_candidates]:
        candidate_id = _stable_id("cand", surface)
        candidate_occurrences = []
        for oid, start, end, _, _ in sorted(rows, key=lambda x: (x[0], x[1], x[2])):
            evidence_id = _stable_id(
                "ev", f"{oid}\0{start}\0{end}\0{surface}"
            )
            evidence.append({
                "evidence_id": evidence_id,
                "kind": "RECURRENCE",
                "observation_id": oid,
                "start": start,
                "end": end,
            })
            candidate_occurrences.append({
                "observation_id": oid,
                "start": start,
                "end": end,
                "evidence_ids": [evidence_id],
            })
        candidates.append({
            "candidate_id": candidate_id,
            "surface": surface,
            "occurrences": candidate_occurrences,
        })

    return {
        "schema_version": 1,
        "input_digest": public_observation_digest(observations),
        "learner_id": learner_id,
        "run_id": run_id,
        "candidates": candidates,
        "evidence": evidence,
    }
