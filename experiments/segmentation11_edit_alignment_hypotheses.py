"""Independent edit-alignment hypothesis enumerator for SEG-11.

This module is an analysis-only probe. It does not alter the candidate generator
or choose a segmentation path. It emits all qualifying contiguous target spans
and all optimal LCS alignments for each span.
"""
from __future__ import annotations

from typing import Iterable


def _lcs_alignments(left: str, right: str) -> tuple[int, list[list[list[int]]]]:
    """Return LCS length and all distinct optimal index-pair alignments."""
    rows, cols = len(left), len(right)
    dp = [[0] * (cols + 1) for _ in range(rows + 1)]
    for i in range(rows - 1, -1, -1):
        for j in range(cols - 1, -1, -1):
            if left[i] == right[j]:
                dp[i][j] = 1 + dp[i + 1][j + 1]
            else:
                dp[i][j] = max(dp[i + 1][j], dp[i][j + 1])

    memo: dict[tuple[int, int], set[tuple[tuple[int, int], ...]]] = {}

    def walk(i: int, j: int) -> set[tuple[tuple[int, int], ...]]:
        key = (i, j)
        if key in memo:
            return memo[key]
        if i == rows or j == cols:
            return {()}
        best = dp[i][j]
        found: set[tuple[tuple[int, int], ...]] = set()
        if left[i] == right[j] and 1 + dp[i + 1][j + 1] == best:
            found.update(((i, j),) + tail for tail in walk(i + 1, j + 1))
        # Equal symbols do not make the alignment unique. Keep optimal skip
        # paths too; repeated characters can map to different source indices.
        if dp[i + 1][j] == best:
            found.update(walk(i + 1, j))
        if dp[i][j + 1] == best:
            found.update(walk(i, j + 1))
        memo[key] = found
        return found

    alignments = sorted(walk(0, 0))
    return dp[0][0], [
        [[left_index, right_index] for left_index, right_index in alignment]
        for alignment in alignments
    ]


def _alignment_boundary_support(
    alignments: list[list[list[int]]],
    candidate_length: int,
    target_length: int,
) -> dict[str, float]:
    """Report four independent endpoint-match rates across optimal alignments."""
    if not alignments:
        return {
            "candidate_left_boundary_match_rate": 0.0,
            "candidate_right_boundary_match_rate": 0.0,
            "target_left_boundary_match_rate": 0.0,
            "target_right_boundary_match_rate": 0.0,
        }

    counts = {
        "candidate_left_boundary_match_rate": 0,
        "candidate_right_boundary_match_rate": 0,
        "target_left_boundary_match_rate": 0,
        "target_right_boundary_match_rate": 0,
    }
    for alignment in alignments:
        pairs = set(tuple(pair) for pair in alignment)
        counts["candidate_left_boundary_match_rate"] += any(i == 0 for i, _ in pairs)
        counts["candidate_right_boundary_match_rate"] += any(i == candidate_length - 1 for i, _ in pairs)
        counts["target_left_boundary_match_rate"] += any(j == 0 for _, j in pairs)
        counts["target_right_boundary_match_rate"] += any(j == target_length - 1 for _, j in pairs)
    return {key: value / len(alignments) for key, value in counts.items()}


def enumerate_edit_hypotheses(
    candidates: Iterable[str],
    targets: dict[str, str],
    *,
    min_candidate_coverage: float = 2 / 3,
    min_target_coverage: float = 2 / 3,
    max_length_delta: int = 1,
) -> dict:
    """Enumerate competing approximate spans without selecting a winner."""
    if not 0 < min_candidate_coverage <= 1:
        raise ValueError("min_candidate_coverage must be in (0, 1]")
    if not 0 < min_target_coverage <= 1:
        raise ValueError("min_target_coverage must be in (0, 1]")
    if type(max_length_delta) is not int or max_length_delta < 0:
        raise ValueError("max_length_delta must be a non-negative integer")

    unique_candidates = sorted(set(candidates))
    if not unique_candidates or any(not isinstance(x, str) or not x for x in unique_candidates):
        raise ValueError("candidates must contain non-empty strings")
    if not targets or any(not isinstance(k, str) or not k or not isinstance(v, str) or not v
                          for k, v in targets.items()):
        raise ValueError("targets must map non-empty IDs to non-empty strings")

    result = {}
    for observation_id, text in sorted(targets.items()):
        hypotheses = []
        for candidate in unique_candidates:
            min_span = max(1, len(candidate) - max_length_delta)
            max_span = min(len(text), len(candidate) + max_length_delta)
            for start in range(len(text)):
                for end in range(start + min_span, min(len(text), start + max_span) + 1):
                    surface = text[start:end]
                    lcs_length, alignments = _lcs_alignments(candidate, surface)
                    candidate_coverage = lcs_length / len(candidate)
                    target_coverage = lcs_length / len(surface)
                    if (candidate_coverage >= min_candidate_coverage
                            and target_coverage >= min_target_coverage):
                        hypotheses.append({
                            "candidate": candidate,
                            "target_surface": surface,
                            "start": start,
                            "end": end,
                            "lcs_length": lcs_length,
                            "candidate_coverage": candidate_coverage,
                            "target_coverage": target_coverage,
                            "edit_budget_lower_bound": len(candidate) + len(surface) - 2 * lcs_length,
                            "optimal_alignment_count": len(alignments),
                            "optimal_alignments": alignments,
                            **_alignment_boundary_support(
                                alignments, len(candidate), len(surface)
                            ),
                        })
        # A normalized LCS similarity is used only to order hypotheses for
        # inspection. Equal scores share a rank; no hypothesis is discarded.
        for hypothesis in hypotheses:
            hypothesis["normalized_lcs_similarity"] = (
                2 * hypothesis["lcs_length"]
                / (len(hypothesis["candidate"]) + len(hypothesis["target_surface"]))
            )
        ranked = sorted(
            hypotheses,
            key=lambda row: (
                -row["normalized_lcs_similarity"],
                row["start"], row["end"], row["candidate"],
            ),
        )
        previous_score = None
        current_rank = 0
        for position, hypothesis in enumerate(ranked, start=1):
            score = hypothesis["normalized_lcs_similarity"]
            if score != previous_score:
                current_rank = position
                previous_score = score
            hypothesis["inspection_rank"] = current_rank
        hypotheses.sort(key=lambda row: (
            row["start"], row["end"], row["candidate"],
            -row["candidate_coverage"], -row["target_coverage"],
        ))
        hypotheses_by_span: dict[tuple[int, int], list[dict]] = {}
        for hypothesis in hypotheses:
            span_key = (hypothesis["start"], hypothesis["end"])
            hypotheses_by_span.setdefault(span_key, []).append(hypothesis)
        ambiguous_span_count = sum(
            len(rows) > 1 for rows in hypotheses_by_span.values()
        )
        max_competing_candidates_per_span = max(
            (len({row["candidate"] for row in rows}) for rows in hypotheses_by_span.values()),
            default=0,
        )
        result[observation_id] = {
            "text": text,
            "hypotheses": hypotheses,
            "hypothesis_count": len(hypotheses),
            "distinct_span_count": len(hypotheses_by_span),
            "ambiguous_span_count": ambiguous_span_count,
            "max_competing_candidates_per_span": max_competing_candidates_per_span,
        }
    return {
        "schema": "NCA-SEG11-EDIT-ALIGNMENT-HYPOTHESES-01",
        "configuration": {
            "min_candidate_coverage": min_candidate_coverage,
            "min_target_coverage": min_target_coverage,
            "max_length_delta": max_length_delta,
            "selection": "NONE_ALL_QUALIFYING_HYPOTHESES_RETAINED",
            "inspection_order": "NORMALIZED_LCS_SIMILARITY_DENSE_RANK_TIES_RETAINED",
            "boundary_evidence": "FOUR_INDEPENDENT_ENDPOINT_MATCH_RATES_ACROSS_OPTIMAL_ALIGNMENTS_NO_COMPOSITE_SCORE",
        },
        "candidate_surfaces": unique_candidates,
        "targets": result,
        "claim_boundary": "EDIT_ALIGNMENT_HYPOTHESES_ONLY_NOT_MORPHOLOGY_OR_SEMANTICS",
    }
