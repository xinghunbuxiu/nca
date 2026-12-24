"""Sequence-dependence diagnostic for SEGMENTATION-11 candidate discovery.

This is a development control, not a tokenizer or linguistic-validity test.
It compares the raw training order with frequency-preserving within-run shuffles.
"""
from __future__ import annotations

import hashlib
import json
import random
import unicodedata
from collections import Counter
from typing import Mapping, Sequence

from nca.segmentation03_candidate_proposer import propose_candidates

SCHEMA = "NCA-SEG11-SEQUENCE-DEPENDENCE-01"


def _canonical(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _lexical(char: str, *, has_run: bool) -> bool:
    category = unicodedata.category(char)[0]
    return category in {"L", "N"} or (has_run and category == "M")


def shuffle_lexical_runs(text: str, seed: int) -> str:
    """Shuffle code points inside lexical runs; preserve every other position."""
    if not isinstance(text, str) or not text:
        raise ValueError("text must be a non-empty string")
    if type(seed) is not int or seed < 0:
        raise ValueError("seed must be a non-negative integer")

    rng = random.Random(seed)
    chars = list(text)
    index = 0
    while index < len(chars):
        if not _lexical(chars[index], has_run=False):
            index += 1
            continue
        end = index + 1
        while end < len(chars) and _lexical(chars[end], has_run=True):
            end += 1
        run = chars[index:end]
        rng.shuffle(run)
        chars[index:end] = run
        index = end
    return "".join(chars)


def _validate_observations(name: str, observations: Mapping[str, str]) -> dict[str, str]:
    if not isinstance(observations, Mapping) or not observations:
        raise ValueError(f"{name} must be a non-empty mapping")
    result = {}
    for oid, text in observations.items():
        if not isinstance(oid, str) or not oid.strip():
            raise ValueError(f"{name} IDs must be non-empty strings")
        if not isinstance(text, str) or not text:
            raise ValueError(f"{name} texts must be non-empty strings")
        result[oid] = text
    return dict(sorted(result.items()))


def _is_lexical_surface(surface: str) -> bool:
    if not surface:
        return False
    for index, char in enumerate(surface):
        category = unicodedata.category(char)
        if category[0] in {"L", "N"}:
            continue
        if index > 0 and category[0] == "M":
            continue
        return False
    return unicodedata.category(surface[0])[0] in {"L", "N"}


def _occurrences(text: str, surface: str) -> list[dict]:
    rows = []
    start = 0
    while True:
        found = text.find(surface, start)
        if found < 0:
            return rows
        rows.append({"start": found, "end": found + len(surface), "surface": surface})
        start = found + 1


def _run_once(
    training: Mapping[str, str],
    targets: Mapping[str, str],
    *,
    min_length: int,
    max_length: int,
    min_occurrences: int,
    min_distinct_observations: int,
    min_left_context_diversity: int,
    min_right_context_diversity: int,
    max_candidates: int,
) -> dict:
    # Ask the underlying proposer for the full possible occurrence bound, then
    # apply the experiment's cap only after lexical eligibility filtering.
    # Otherwise punctuation/whitespace hypotheses could consume its cap.
    raw_substring_upper_bound = sum(
        sum(max(0, len(text) - start - min_length + 1)
            for start in range(len(text)))
        for text in training.values()
    )
    proposal = propose_candidates(
        training,
        min_length=min_length,
        max_length=max_length,
        min_occurrences=min_occurrences,
        min_distinct_observations=min_distinct_observations,
        min_left_context_diversity=min_left_context_diversity,
        min_right_context_diversity=min_right_context_diversity,
        max_candidates=raw_substring_upper_bound,
        learner_id="seg11-sequence-dependence-v1",
        run_id="deterministic",
    )
    eligible_candidates_before_cap = [
        row for row in proposal["candidates"]
        if _is_lexical_surface(row["surface"])
    ]
    eligible_candidate_count_before_cap = len(eligible_candidates_before_cap)
    eligible_candidates = eligible_candidates_before_cap[:max_candidates]
    candidates = [row["surface"] for row in eligible_candidates]
    target_outputs = {
        oid: [
            span
            for surface in candidates
            for span in _occurrences(text, surface)
        ]
        for oid, text in sorted(targets.items())
    }
    for oid, spans in target_outputs.items():
        spans.sort(key=lambda row: (row["start"], row["end"], row["surface"]))
        for span in spans:
            if targets[oid][span["start"]:span["end"]] != span["surface"]:
                raise AssertionError("candidate projection is not source-aligned")

    candidate_lengths = Counter(str(len(surface)) for surface in candidates)
    recurrence = Counter(
        str(len({row["observation_id"] for row in candidate["occurrences"]}))
        for candidate in eligible_candidates
    )
    left_diversity = Counter()
    right_diversity = Counter()
    training_contexts = {}
    candidate_inventory = []
    for candidate in eligible_candidates:
        surface = candidate["surface"]
        contexts = set()
        for row in candidate["occurrences"]:
            text = training[row["observation_id"]]
            start, end = row["start"], row["end"]
            contexts.add((text[start - 1] if start else "^",
                          text[end] if end < len(text) else "$"))
        training_contexts[surface] = contexts
        left_count = len({pair[0] for pair in contexts})
        right_count = len({pair[1] for pair in contexts})
        left_diversity[str(left_count)] += 1
        right_diversity[str(right_count)] += 1
        candidate_inventory.append({
            "candidate_id": candidate["candidate_id"],
            "surface": surface,
            "codepoint_length": len(surface),
            "training_occurrence_count": len(candidate["occurrences"]),
            "distinct_training_observation_count": len({
                row["observation_id"] for row in candidate["occurrences"]
            }),
            "left_context_diversity": left_count,
            "right_context_diversity": right_count,
            "training_occurrences": candidate["occurrences"],
        })

    # A combination is adjacent only when two candidate spans touch exactly.
    # Overlapping hypotheses remain in the inventory but are not coerced into
    # a non-overlapping segmentation for this diagnostic.
    training_adjacencies = set()
    training_spans_by_observation = {}
    for candidate in eligible_candidates:
        for row in candidate["occurrences"]:
            training_spans_by_observation.setdefault(row["observation_id"], []).append(
                (row["start"], row["end"], candidate["surface"])
            )
    for spans in training_spans_by_observation.values():
        by_start = {}
        for start, end, surface in spans:
            by_start.setdefault(start, []).append((end, surface))
        for start, end, left_surface in spans:
            for right_surface in {
                surface for next_end, surface in by_start.get(end, [])
            }:
                training_adjacencies.add((left_surface, right_surface))

    target_adjacencies = []
    target_hit_surfaces = set()
    target_occurrence_count = 0
    new_context_occurrence_count = 0
    for oid, spans in target_outputs.items():
        by_start = {}
        for span in spans:
            by_start.setdefault(span["start"], []).append(span)
        for left in spans:
            for right in by_start.get(left["end"], []):
                pair = (left["surface"], right["surface"])
                target_adjacencies.append({
                    "observation_id": oid,
                    "left": {"surface": pair[0], "start": left["start"], "end": left["end"]},
                    "right": {"surface": pair[1], "start": right["start"], "end": right["end"]},
                    "seen_adjacent_in_training": pair in training_adjacencies,
                })
        for span in spans:
            surface = span["surface"]
            target_hit_surfaces.add(surface)
            target_occurrence_count += 1
            text = targets[oid]
            context = (
                text[span["start"] - 1] if span["start"] else "^",
                text[span["end"]] if span["end"] < len(text) else "$",
            )
            if context not in training_contexts[surface]:
                new_context_occurrence_count += 1

    return {
        "proposal_input_digest": proposal["input_digest"],
        "eligible_candidate_count_before_cap": eligible_candidate_count_before_cap,
        "candidate_count": len(candidates),
        "multi_codepoint_candidate_count": sum(len(surface) > 1 for surface in candidates),
        "candidate_inventory": candidate_inventory,
        "candidate_lengths": dict(sorted(candidate_lengths.items(), key=lambda x: int(x[0]))),
        "distinct_training_observation_recurrence": dict(sorted(recurrence.items(), key=lambda x: int(x[0]))),
        "left_context_diversity": dict(sorted(left_diversity.items(), key=lambda x: int(x[0]))),
        "right_context_diversity": dict(sorted(right_diversity.items(), key=lambda x: int(x[0]))),
        "target_candidate_surface_count": len(target_hit_surfaces),
        "target_occurrence_count": target_occurrence_count,
        "new_target_context_occurrence_count": new_context_occurrence_count,
        "target_adjacent_candidate_pair_count": len(target_adjacencies),
        "target_unseen_adjacent_candidate_pair_count": sum(
            not row["seen_adjacent_in_training"] for row in target_adjacencies
        ),
        "target_adjacencies": target_adjacencies,
        "target_count": len(targets),
        "no_proposal_target_count": sum(not rows for rows in target_outputs.values()),
        "target_outputs": target_outputs,
    }


def _distribution(values: Sequence[int]) -> dict:
    ordered = sorted(values)
    if not ordered:
        return {"count": 0, "min": None, "median": None, "max": None}
    middle = len(ordered) // 2
    median = (
        ordered[middle] if len(ordered) % 2
        else (ordered[middle - 1] + ordered[middle]) / 2
    )
    return {
        "count": len(ordered),
        "min": ordered[0],
        "median": median,
        "max": ordered[-1],
    }


def run_sequence_dependence_diagnostic(
    training: Mapping[str, str],
    targets: Mapping[str, str],
    *,
    seeds: Sequence[int] = tuple(range(32)),
    min_length: int = 1,
    max_length: int = 5,
    min_occurrences: int = 3,
    min_distinct_observations: int = 2,
    min_left_context_diversity: int = 2,
    min_right_context_diversity: int = 2,
    max_candidates: int = 64,
) -> dict:
    """Compare observed candidate discovery with deterministic shuffled controls."""
    train = _validate_observations("training", training)
    test = _validate_observations("targets", targets)
    if set(train) & set(test):
        raise ValueError("training and target IDs must be disjoint")
    seed_list = list(seeds)
    if (not seed_list or any(type(seed) is not int or seed < 0 for seed in seed_list)
            or len(seed_list) != len(set(seed_list))):
        raise ValueError("seeds must be unique non-negative integers")

    options = {
        "min_length": min_length,
        "max_length": max_length,
        "min_occurrences": min_occurrences,
        "min_distinct_observations": min_distinct_observations,
        "min_left_context_diversity": min_left_context_diversity,
        "min_right_context_diversity": min_right_context_diversity,
        "max_candidates": max_candidates,
    }
    observed = _run_once(train, test, **options)
    null_runs = []
    for seed in seed_list:
        shuffled = {
            oid: shuffle_lexical_runs(
                text,
                int(hashlib.sha256(f"{seed}\\0{oid}".encode("utf-8")).hexdigest()[:16], 16),
            )
            for oid, text in train.items()
        }
        changed_observation_count = sum(
            shuffled[oid] != train[oid] for oid in train
        )
        changed_codepoint_count = sum(
            left != right
            for oid in train
            for left, right in zip(train[oid], shuffled[oid])
        )
        if any(len(shuffled[oid]) != len(train[oid]) for oid in train):
            raise AssertionError("shuffle changed an observation's code-point length")
        result = _run_once(shuffled, test, **options)
        null_runs.append({
            "seed": seed,
            "training_input_digest": _digest(shuffled),
            "changed_observation_count": changed_observation_count,
            "changed_codepoint_count": changed_codepoint_count,
            "is_noop_replicate": changed_codepoint_count == 0,
            "summary": {key: value for key, value in result.items() if key != "target_outputs"},
        })

    scalar_fields = (
        "eligible_candidate_count_before_cap", "candidate_count",
        "multi_codepoint_candidate_count", "target_candidate_surface_count",
        "target_occurrence_count", "new_target_context_occurrence_count",
        "target_adjacent_candidate_pair_count",
        "target_unseen_adjacent_candidate_pair_count",
        "no_proposal_target_count",
        "changed_observation_count", "changed_codepoint_count",
    )
    null_distributions = {
        field: _distribution([
            row[field] if field in row else row["summary"][field]
            for row in null_runs
        ])
        for field in scalar_fields
    }
    return {
        "schema": SCHEMA,
        "input_manifest_sha256": _digest({
            "training": train,
            "targets": test,
            "options": options,
            "seeds": seed_list,
        }),
        "training_observation_count": len(train),
        "target_observation_count": len(test),
        "configuration": options,
        "configuration_sha256": _digest(options),
        "null_control": {
            "kind": "WITHIN_OBSERVATION_LEXICAL_RUN_CODEPOINT_SHUFFLE",
            "seed_count": len(seed_list),
            "seeds": seed_list,
            "no_op_replicate_count": sum(row["is_noop_replicate"] for row in null_runs),
            "effective_shuffle_replicate_count": sum(not row["is_noop_replicate"] for row in null_runs),
            "preserves": [
                "per-observation code-point length",
                "per-observation lexical-run character multiset",
                "punctuation and whitespace positions",
                "observation boundaries",
            ],
            "breaks": "local code-point order inside lexical runs",
            "runs": null_runs,
            "scalar_distributions": null_distributions,
        },
        "observed": observed,
        "interpretation": "SEQUENCE_DEPENDENCE_DEVELOPMENT_DIAGNOSTIC_ONLY_NOT_LINGUISTIC_VALIDITY",
        "gold_labels_used": False,
        "linguistic_correctness_established": False,
        "natural_source_eligibility_established": False,
    }
