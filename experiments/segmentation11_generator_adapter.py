"""Common-input SEGMENTATION-11 diagnostic adapters for two candidate methods.

This module does not create P2 reviewer pairs. It preserves each method's
candidate span set so that overlapping hypotheses and abstentions are visible.
"""
from __future__ import annotations

import hashlib
import json
import unicodedata
from collections import Counter, defaultdict
from typing import Mapping

from nca.segmentation03_candidate_proposer import propose_candidates

SCHEMA = "NCA-SEG11-GENERATOR-ADAPTER-01"


def _canonical(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _sha(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _validate_split(name: str, observations: Mapping[str, str]) -> list[dict]:
    if not isinstance(observations, Mapping) or not observations:
        raise ValueError(f"{name} observations must be a non-empty mapping")
    rows = []
    for oid, text in observations.items():
        if not isinstance(oid, str) or not oid.strip():
            raise ValueError(f"{name} observation IDs must be non-empty strings")
        if not isinstance(text, str) or not text:
            raise ValueError(f"{name} observation text must be non-empty strings")
        rows.append({"observation_id": oid, "text": text})
    return sorted(rows, key=lambda row: row["observation_id"])


def _is_lexical_surface(surface: str) -> bool:
    """Reject whitespace and punctuation from token hypotheses.

    A candidate must start with a Unicode letter or number; subsequent code
    points may be letters, numbers, or combining marks. This prevents sentence
    delimiters from becoming learned vocabulary items (for example 国。).
    """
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


def _all_occurrences(text: str, surface: str):
    start = 0
    while True:
        found = text.find(surface, start)
        if found < 0:
            return
        yield found, found + len(surface)
        start = found + 1


def _candidate_record(text: str, start: int, end: int) -> dict:
    return {"start": start, "end": end, "surface": text[start:end]}


def _method_a_longest_match(
    training: Mapping[str, str],
    targets: Mapping[str, str],
    *,
    min_occurrences: int,
    min_distinct_observations: int,
    max_length: int,
) -> tuple[dict, dict]:
    counts: Counter[str] = Counter()
    observers: dict[str, set[str]] = defaultdict(set)
    for oid, text in sorted(training.items()):
        for start in range(len(text)):
            for end in range(start + 1, min(len(text), start + max_length) + 1):
                surface = text[start:end]
                if not _is_lexical_surface(surface):
                    continue
                counts[surface] += 1
                observers[surface].add(oid)

    lexicon = [
        surface for surface, count in counts.items()
        if count >= min_occurrences
        and len(observers[surface]) >= min_distinct_observations
    ]
    lexicon.sort(key=lambda surface: (-len(surface), surface))

    projected = {}
    for oid, text in sorted(targets.items()):
        spans = []
        cursor = 0
        while cursor < len(text):
            match = next(
                (surface for surface in lexicon if text.startswith(surface, cursor)),
                None,
            )
            if match is None:
                cursor += 1
                continue
            spans.append(_candidate_record(text, cursor, cursor + len(match)))
            cursor += len(match)
        projected[oid] = spans

    config = {
        "min_occurrences": min_occurrences,
        "min_distinct_observations": min_distinct_observations,
        "max_length": max_length,
        "projection": "greedy_longest_non_overlapping",
        "candidate_character_policy": "UNICODE_LETTER_NUMBER_WITH_COMBINING_MARKS; NO_WHITESPACE_OR_PUNCTUATION",
    }
    return projected, config


def _method_b_segmentation03(
    training: Mapping[str, str],
    targets: Mapping[str, str],
    *,
    min_occurrences: int,
    min_distinct_observations: int,
    min_left_context_diversity: int,
    min_right_context_diversity: int,
    max_length: int,
    max_candidates: int,
) -> tuple[dict, dict]:
    proposal = propose_candidates(
        training,
        min_occurrences=min_occurrences,
        min_distinct_observations=min_distinct_observations,
        min_left_context_diversity=min_left_context_diversity,
        min_right_context_diversity=min_right_context_diversity,
        max_length=max_length,
        max_candidates=max_candidates,
        learner_id="segmentation03-common-input-adapter-v1",
        run_id="deterministic",
    )
    surfaces = [
        row["surface"] for row in proposal["candidates"]
        if _is_lexical_surface(row["surface"])
    ]
    projected = {}
    for oid, text in sorted(targets.items()):
        spans = {
            (start, end)
            for surface in surfaces
            for start, end in _all_occurrences(text, surface)
        }
        projected[oid] = [
            _candidate_record(text, start, end)
            for start, end in sorted(spans)
        ]

    config = {
        "min_occurrences": min_occurrences,
        "min_distinct_observations": min_distinct_observations,
        "min_left_context_diversity": min_left_context_diversity,
        "min_right_context_diversity": min_right_context_diversity,
        "max_length": max_length,
        "max_candidates": max_candidates,
        "projection": "all_overlapping_candidate_occurrences",
        "candidate_character_policy": "UNICODE_LETTER_NUMBER_WITH_COMBINING_MARKS; NO_WHITESPACE_OR_PUNCTUATION",
        "proposal_input_digest": proposal["input_digest"],
    }
    return projected, config



def _target_length_bucket(length: int) -> str:
    if length <= 8:
        return "1-8"
    if length <= 16:
        return "9-16"
    if length <= 32:
        return "17-32"
    return "33+"


def _span_length_bucket(length: int) -> str:
    if length == 1:
        return "1"
    if length == 2:
        return "2"
    if length <= 4:
        return "3-4"
    return "5+"


def _position_quartile(position: float) -> str:
    # Clamp end-exclusive boundaries at 1.0 into the final quartile.
    quartile = min(3, max(0, int(position * 4)))
    return ("Q1", "Q2", "Q3", "Q4")[quartile]


def _build_span_stratification(targets: Mapping[str, str], outputs: Mapping[str, list]) -> dict:
    target_lengths = {
        "1-8": {"target_count": 0, "span_count": 0},
        "9-16": {"target_count": 0, "span_count": 0},
        "17-32": {"target_count": 0, "span_count": 0},
        "33+": {"target_count": 0, "span_count": 0},
    }
    span_lengths = {
        key: {"span_count": 0}
        for key in ("1", "2", "3-4", "5+")
    }
    start_positions = {
        key: {"span_count": 0}
        for key in ("Q1", "Q2", "Q3", "Q4")
    }
    end_positions = {
        key: {"span_count": 0}
        for key in ("Q1", "Q2", "Q3", "Q4")
    }
    total_spans = 0
    no_proposal_targets = 0

    for target_id, text in sorted(targets.items()):
        target_bucket = _target_length_bucket(len(text))
        target_lengths[target_bucket]["target_count"] += 1
        spans = outputs[target_id]
        target_lengths[target_bucket]["span_count"] += len(spans)
        if not spans:
            no_proposal_targets += 1
        denominator = max(1, len(text))
        for span in spans:
            span_length = span["end"] - span["start"]
            span_lengths[_span_length_bucket(span_length)]["span_count"] += 1
            start_positions[_position_quartile(span["start"] / denominator)]["span_count"] += 1
            end_positions[_position_quartile(span["end"] / denominator)]["span_count"] += 1
            total_spans += 1

    return {
        "target_length": target_lengths,
        "span_length": span_lengths,
        "relative_start_position": start_positions,
        "relative_end_position": end_positions,
        "target_count": len(targets),
        "span_count": total_spans,
        "no_proposal_target_count": no_proposal_targets,
        "position_definition": "zero_based_boundary_divided_by_target_code_point_length; quartiles Q1-Q4",
    }


def run_common_input_diagnostic(
    training: Mapping[str, str],
    targets: Mapping[str, str],
    *,
    a_min_occurrences: int = 3,
    a_min_distinct_observations: int = 2,
    a_max_length: int = 5,
    b_min_occurrences: int = 3,
    b_min_distinct_observations: int = 2,
    b_min_left_context_diversity: int = 2,
    b_min_right_context_diversity: int = 2,
    b_max_length: int = 5,
    b_max_candidates: int = 64,
) -> dict:
    """Run two distinct methods against one frozen train/target input manifest.

    Training and target IDs must be disjoint. Gold labels are neither accepted
    nor read. This is a development diagnostic, not a blind-panel submission.
    """
    train_rows = _validate_split("training", training)
    target_rows = _validate_split("targets", targets)
    train_ids = {row["observation_id"] for row in train_rows}
    target_ids = {row["observation_id"] for row in target_rows}
    if train_ids & target_ids:
        raise ValueError("training and target observation IDs must be disjoint")

    input_manifest = {
        "schema": SCHEMA,
        "training": train_rows,
        "targets": target_rows,
    }
    input_digest = _sha(input_manifest)

    output_a, config_a = _method_a_longest_match(
        training, targets,
        min_occurrences=a_min_occurrences,
        min_distinct_observations=a_min_distinct_observations,
        max_length=a_max_length,
    )
    output_b, config_b = _method_b_segmentation03(
        training, targets,
        min_occurrences=b_min_occurrences,
        min_distinct_observations=b_min_distinct_observations,
        min_left_context_diversity=b_min_left_context_diversity,
        min_right_context_diversity=b_min_right_context_diversity,
        max_length=b_max_length,
        max_candidates=b_max_candidates,
    )

    def method_record(method_id: str, method_name: str, config: dict, outputs: dict) -> dict:
        return {
            "method_id": method_id,
            "method_name": method_name,
            "input_manifest_sha256": input_digest,
            "config": config,
            "config_sha256": _sha(config),
            "outputs": outputs,
            "output_sha256": _sha(outputs),
        }

    methods = [
        method_record(
            "A", "frequency_trained_greedy_longest_match_v1",
            config_a, output_a,
        ),
        method_record(
            "B", "segmentation03_evidence_proposer_all_overlapping_v1",
            config_b, output_b,
        ),
    ]

    for method in methods:
        if method["input_manifest_sha256"] != input_digest:
            raise AssertionError("method input manifest mismatch")
        for oid, spans in method["outputs"].items():
            source = targets[oid]
            seen = set()
            for row in spans:
                start, end = row["start"], row["end"]
                if (type(start) is not int or type(end) is not int
                        or start < 0 or end <= start or end > len(source)
                        or source[start:end] != row["surface"]):
                    raise AssertionError("candidate span is not source-aligned")
                if (start, end) in seen:
                    raise AssertionError("duplicate candidate span")
                seen.add((start, end))

    a_outputs = methods[0]["outputs"]
    b_outputs = methods[1]["outputs"]
    per_target = {}
    for oid in sorted(targets):
        a_spans = {(row["start"], row["end"]) for row in a_outputs[oid]}
        b_spans = {(row["start"], row["end"]) for row in b_outputs[oid]}
        union = a_spans | b_spans
        shared = a_spans & b_spans
        def relation_counts(spans: set[tuple[int, int]]) -> dict:
            ordered = sorted(spans)
            overlapping = nested = crossing = 0
            for index, left in enumerate(ordered):
                for right in ordered[index + 1:]:
                    if left[0] >= right[1] or right[0] >= left[1]:
                        continue
                    overlapping += 1
                    left_contains = left[0] <= right[0] and right[1] <= left[1]
                    right_contains = right[0] <= left[0] and left[1] <= right[1]
                    if left_contains or right_contains:
                        nested += 1
                    else:
                        crossing += 1
            return {
                "overlapping_pairs": overlapping,
                "nested_pairs": nested,
                "crossing_pairs": crossing,
            }

        a_relations = relation_counts(a_spans)
        b_relations = relation_counts(b_spans)
        symmetric_difference = a_spans ^ b_spans
        if not union:
            comparison_status = "BOTH_NO_PROPOSAL"
            jaccard = None
        elif not shared:
            comparison_status = "DISJOINT_INVENTORIES"
            jaccard = 0.0
        elif a_spans == b_spans:
            comparison_status = "EXACT_INVENTORY_MATCH"
            jaccard = 1.0
        else:
            comparison_status = "PARTIAL_INVENTORY_OVERLAP"
            jaccard = len(shared) / len(union)
        target_length = len(targets[oid])
        per_target[oid] = {
            "target_length_code_points": target_length,
            "method_a_span_count": len(a_spans),
            "method_b_span_count": len(b_spans),
            "span_count_delta_b_minus_a": len(b_spans) - len(a_spans),
            "exact_shared_span_count": len(shared),
            "method_a_only_span_count": len(a_spans - b_spans),
            "method_b_only_span_count": len(b_spans - a_spans),
            "symmetric_difference_span_count": len(symmetric_difference),
            "exact_span_jaccard": jaccard,
            "inventory_comparison_status": comparison_status,
            "method_a_spans_per_100_code_points": len(a_spans) * 100 / target_length,
            "method_b_spans_per_100_code_points": len(b_spans) * 100 / target_length,
            "method_a_span_relations": a_relations,
            "method_b_span_relations": b_relations,
            "overlapping_pair_delta_b_minus_a": b_relations["overlapping_pairs"] - a_relations["overlapping_pairs"],
            "nested_pair_delta_b_minus_a": b_relations["nested_pairs"] - a_relations["nested_pairs"],
            "crossing_pair_delta_b_minus_a": b_relations["crossing_pairs"] - a_relations["crossing_pairs"],
            "method_b_overlapping_span_pair_count": b_relations["overlapping_pairs"],
            "method_a_no_proposal": not a_spans,
            "method_b_no_proposal": not b_spans,
        }


    structural_difference_targets = [
        {
            "target_id": target_id,
            "inventory_comparison_status": row["inventory_comparison_status"],
            "symmetric_difference_span_count": row["symmetric_difference_span_count"],
            "exact_span_jaccard": row["exact_span_jaccard"],
            "span_count_delta_b_minus_a": row["span_count_delta_b_minus_a"],
            "overlapping_pair_delta_b_minus_a": row["overlapping_pair_delta_b_minus_a"],
            "nested_pair_delta_b_minus_a": row["nested_pair_delta_b_minus_a"],
            "crossing_pair_delta_b_minus_a": row["crossing_pair_delta_b_minus_a"],
        }
        for target_id, row in sorted(
            per_target.items(),
            key=lambda item: (
                -item[1]["symmetric_difference_span_count"],
                item[0],
            ),
        )
    ]

    span_stratification = {
        "method_a": _build_span_stratification(targets, a_outputs),
        "method_b": _build_span_stratification(targets, b_outputs),
    }
    for method_key, outputs in (("method_a", a_outputs), ("method_b", b_outputs)):
        diagnostic = span_stratification[method_key]
        expected_spans = sum(len(rows) for rows in outputs.values())
        if diagnostic["span_count"] != expected_spans:
            raise AssertionError("span stratification does not conserve candidate count")
        if diagnostic["target_count"] != len(targets):
            raise AssertionError("target-length stratification does not conserve target count")
        for dimension in ("span_length", "relative_start_position", "relative_end_position", "target_length"):
            if sum(row["span_count"] for row in diagnostic[dimension].values()) != expected_spans:
                raise AssertionError(f"{dimension} strata do not conserve candidate count")

    return {
        "schema": SCHEMA,
        "input_manifest_sha256": input_digest,
        "training_observation_count": len(train_rows),
        "target_observation_count": len(target_rows),
        "methods": methods,
        "target_texts": dict(sorted(targets.items())),
        "comparison": {
            "same_exact_input_manifest": (
                methods[0]["input_manifest_sha256"]
                == methods[1]["input_manifest_sha256"]
            ),
            "different_method_names": methods[0]["method_name"] != methods[1]["method_name"],
            "overlap_preserved_by_method_b": True,
            "candidate_sets_are_not_single_segmentation_claims": True,
            "per_target_span_diagnostics": per_target,
            "structural_difference_targets": structural_difference_targets,
            "span_stratification": span_stratification,
        },
        "interpretation": "DEVELOPMENT_DIAGNOSTIC_ONLY_NO_P2_REVIEW_NO_WINNER",
        "gold_labels_used": False,
        "linguistic_correctness_established": False,
        "natural_source_eligibility_established": False,
        "panel_ready": False,
    }
