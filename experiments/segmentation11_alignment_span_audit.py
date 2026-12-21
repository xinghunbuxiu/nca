"""Evaluation-only span audit for SEG-11 approximate alignment hypotheses.

Expected spans are supplied only to this evaluator after hypothesis generation;
they must never be passed into the candidate proposer or alignment enumerator.
"""
from __future__ import annotations


def audit_expected_spans(
    generated: dict,
    expected_spans: dict[str, tuple[int, int]],
) -> dict:
    targets = generated.get("targets")
    if not isinstance(targets, dict) or set(targets) != set(expected_spans):
        raise ValueError("expected span IDs must exactly match generated target IDs")

    per_target = {}
    total_hypotheses = 0
    exact_expected_span_hypotheses = 0
    off_target_hypotheses = 0
    missed_expected_spans = 0
    expected_span_candidate_counts = []

    for observation_id, expected in sorted(expected_spans.items()):
        if (not isinstance(expected, tuple) or len(expected) != 2
                or any(type(value) is not int for value in expected)
                or expected[0] < 0 or expected[1] <= expected[0]):
            raise ValueError(f"invalid expected span for {observation_id}")
        target = targets[observation_id]
        text = target["text"]
        start, end = expected
        if end > len(text):
            raise ValueError(f"expected span exceeds target text for {observation_id}")

        hypotheses = target["hypotheses"]
        expected_rows = [
            row for row in hypotheses
            if row["start"] == start and row["end"] == end
        ]
        expected_rank = min(
            (row.get("inspection_rank", 0) for row in expected_rows),
            default=None,
        )
        top_rank_tie_count = sum(
            row.get("inspection_rank") == 1 for row in hypotheses
        )
        off_rows = [
            row for row in hypotheses
            if (row["start"], row["end"]) != expected
        ]
        candidate_count = len({row["candidate"] for row in expected_rows})
        total_hypotheses += len(hypotheses)
        exact_expected_span_hypotheses += len(expected_rows)
        off_target_hypotheses += len(off_rows)
        missed_expected_spans += not bool(expected_rows)
        expected_span_candidate_counts.append(candidate_count)
        per_target[observation_id] = {
            "expected_span": {"start": start, "end": end, "surface": text[start:end]},
            "expected_span_hypothesis_count": len(expected_rows),
            "candidate_count_on_expected_span": candidate_count,
            "off_target_hypothesis_count": len(off_rows),
            "total_hypothesis_count": len(hypotheses),
            "expected_span_found": bool(expected_rows),
            "best_inspection_rank": expected_rank,
            "top_rank_tie_count": top_rank_tie_count,
            "expected_span_in_top_rank": expected_rank == 1,
        }

    return {
        "schema": "NCA-SEG11-ALIGNMENT-SPAN-AUDIT-01",
        "evaluation_only": True,
        "expected_spans_passed_to_generator": False,
        "target_count": len(expected_spans),
        "total_hypothesis_count": total_hypotheses,
        "expected_span_hypothesis_count": exact_expected_span_hypotheses,
        "off_target_hypothesis_count": off_target_hypotheses,
        "targets_missing_expected_span": missed_expected_spans,
        "targets_expected_span_top_rank": sum(
            row["expected_span_in_top_rank"] for row in per_target.values()
        ),
        "mean_candidates_on_expected_span": (
            sum(expected_span_candidate_counts) / len(expected_span_candidate_counts)
            if expected_span_candidate_counts else 0.0
        ),
        "per_target": per_target,
        "interpretation": "CONTROLLED_SPAN_RECOVERY_AND_BOUNDARY_NOISE_ONLY_NOT_LINGUISTIC_PRECISION",
    }
