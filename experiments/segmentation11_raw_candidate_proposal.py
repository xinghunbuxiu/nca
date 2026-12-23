"""SEG-11 raw-input candidate proposal adapter (controlled method comparison).

Two deliberately simple proposal policies share an immutable raw-text input:
FREQUENCY_OVERLAP retains every qualifying occurrence; LONGEST_MATCH emits a
greedy non-overlapping projection. Neither policy claims linguistic truth.
Offsets are Unicode code-point, zero-based, half-open. Empty output is ABSTAIN.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from typing import Mapping

SCHEMA = "NCA-SEG11-RAW-CANDIDATE-PROPOSAL-01"


class ProposalError(ValueError):
    pass


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _validate(observations, field):
    if not isinstance(observations, Mapping) or not observations:
        raise ProposalError(f"{field} must be a non-empty mapping")
    clean = {}
    for key, value in observations.items():
        if not isinstance(key, str) or not key.strip() or not isinstance(value, str) or not value:
            raise ProposalError(f"{field} requires non-empty string IDs and raw text")
        if key in clean:
            raise ProposalError(f"duplicate {field} ID")
        clean[key] = value
    return dict(sorted(clean.items()))


def propose_raw_candidates(training, targets, *, method, min_length=1,
                            max_length=5, min_occurrences=3,
                            min_distinct_observations=2, max_candidates=128,
                            code_revision="unreleased", config=None,
                            training_contexts=None):
    """Run one deterministic proposal policy without normalizing source text."""
    training = _validate(training, "training")
    targets = _validate(targets, "targets")
    if set(training) & set(targets):
        raise ProposalError("training and target observation IDs must be disjoint")
    training_texts = set(training.values())
    if training_texts.intersection(targets.values()):
        raise ProposalError("exact raw-text duplicates across training and targets are leakage")
    if training_contexts is None:
        training_contexts = {}
    if not isinstance(training_contexts, Mapping):
        raise ProposalError("training_contexts must be a mapping")
    if set(training_contexts) - set(training):
        raise ProposalError("training_contexts contains unknown observation IDs")
    if any(not isinstance(v, str) or not v.strip() for v in training_contexts.values()):
        raise ProposalError("context IDs must be non-empty strings")
    training_contexts = dict(sorted(training_contexts.items()))
    if method not in {"FREQUENCY_OVERLAP", "LONGEST_MATCH"}:
        raise ProposalError("unsupported proposal method")
    values = (min_length, max_length, min_occurrences,
              min_distinct_observations, max_candidates)
    if any(type(x) is not int for x in values):
        raise ProposalError("integer configuration values required")
    if min_length < 1 or max_length < min_length or min_occurrences < 1 or min_distinct_observations < 1 or max_candidates < 0:
        raise ProposalError("invalid proposal bounds")
    if not isinstance(code_revision, str) or not code_revision.strip():
        raise ProposalError("code_revision is required")
    config = dict(config or {})
    config.update({"method": method, "min_length": min_length,
                   "max_length": max_length, "min_occurrences": min_occurrences,
                   "min_distinct_observations": min_distinct_observations,
                   "max_candidates": max_candidates})
    stats = defaultdict(list)
    for oid, text in training.items():
        for start in range(len(text)):
            for end in range(start + min_length, min(len(text), start + max_length) + 1):
                stats[text[start:end]].append((oid, start, end))
    eligible = []
    for surface, rows in stats.items():
        if len(rows) >= min_occurrences and len({r[0] for r in rows}) >= min_distinct_observations:
            eligible.append(surface)
    eligible.sort(key=lambda s: (-len(s), -len(stats[s]), s))
    eligible = eligible[:max_candidates]
    target_results = []
    for oid, text in targets.items():
        proposals = []
        if method == "FREQUENCY_OVERLAP":
            for surface in eligible:
                cursor = 0
                while True:
                    start = text.find(surface, cursor)
                    if start < 0:
                        break
                    proposals.append((start, start + len(surface), surface))
                    cursor = start + 1
        else:
            cursor = 0
            while cursor < len(text):
                surface = next((s for s in eligible if text.startswith(s, cursor)), None)
                if surface is None:
                    cursor += 1
                else:
                    proposals.append((cursor, cursor + len(surface), surface))
                    cursor += len(surface)
        proposals = sorted(set(proposals), key=lambda x: (x[0], x[1], x[2]))
        spans = [{
            "span_id": "span-" + hashlib.sha256(f"{oid}\\0{start}\\0{end}\\0{surface}".encode("utf-8")).hexdigest()[:20],
            "start": start, "end": end, "surface": surface,
            "coordinate_system": "UNICODE_CODEPOINT_ZERO_BASED_HALF_OPEN",
            "evidence_training_observation_ids": sorted({r[0] for r in stats[surface]}),
            "evidence_training_occurrences": [{"observation_id": r[0], "start": r[1], "end": r[2], "context_id": training_contexts.get(r[0])} for r in sorted(stats[surface])],
            "evidence_distinct_context_ids": sorted({training_contexts[r[0]] for r in stats[surface] if r[0] in training_contexts}),
            "evidence_distinct_context_count": len({training_contexts[r[0]] for r in stats[surface] if r[0] in training_contexts}),
        } for start, end, surface in proposals]
        target_results.append({"observation_id": oid,
                               "source_text_digest": _digest({"text": text}),
                               "decision_state": "PROPOSED" if spans else "ABSTAIN",
                               "abstention_reason": None if spans else "NO_ELIGIBLE_MATCH",
                               "spans": spans})
    input_manifest = {"training": training, "targets": targets,
                      "training_contexts": training_contexts}
    core = {"schema": SCHEMA, "method": method, "code_revision": code_revision,
            "config": config, "input_digest": _digest(input_manifest),
            "training_observation_count": len(training),
            "target_observation_count": len(targets), "targets": target_results}
    return {**core, "config_digest": _digest(config),
            "output_digest": _digest(core),
            "claim_boundary": "CONTROLLED_RAW_SUBSTRING_PROPOSAL_ONLY_NOT_LINGUISTIC_VALIDITY"}
