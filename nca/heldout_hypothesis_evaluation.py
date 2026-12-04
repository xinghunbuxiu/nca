"""Evaluate generated structural hypotheses on isolated held-out articles.

The evaluator consumes an already-generated hypothesis set and a separately
supplied held-out observation collection. It never passes held-out data to the
generator. Results are scoped observations, not semantic verification.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable

from nca.article_learning import split_article
from nca.cognition import Observation
from nca.structural_hypothesis_generation import StructuralHypothesisSet


@dataclass(frozen=True)
class HypothesisHoldoutResult:
    hypothesis_id: str
    rule_kind: str
    anchor: str
    expected_outcome: str
    status: str
    support_count: int
    challenge_count: int
    unknown_reason: str
    evidence_observation_ids: tuple[str, ...]


@dataclass(frozen=True)
class BaselineResult:
    rule_kind: str
    majority_outcome: str
    evaluated_count: int
    correct_count: int
    accuracy: float


@dataclass(frozen=True)
class HeldoutEvaluation:
    question_id: str
    candidate_id: str
    heldout_observation_ids: tuple[str, ...]
    heldout_source_ids: tuple[str, ...]
    hypothesis_results: tuple[HypothesisHoldoutResult, ...]
    baselines: tuple[BaselineResult, ...]
    interpretation: str = "HELDOUT_STRUCTURAL_OBSERVATION_ONLY"
    truth_verified: bool = False
    semantic_understanding_claimed: bool = False


def _collect_pairs(observations: tuple[Observation, ...], candidate: str,
                   window: int) -> list[tuple[str, str, str]]:
    pairs: list[tuple[str, str, str]] = []
    for article in observations:
        for sentence in split_article(article):
            text = sentence.content
            start = 0
            while True:
                pos = text.find(candidate, start)
                if pos < 0:
                    break
                end = pos + len(candidate)
                left = text[max(0, pos - window):pos]
                right = text[end:min(len(text), end + window)]
                pairs.append((left, right, article.observation_id))
                start = pos + 1
    return pairs


def evaluate_structural_hypotheses_on_heldout(
    hypothesis_set: StructuralHypothesisSet,
    heldout_observations: Iterable[Observation],
    context_window: int = 2,
) -> HeldoutEvaluation:
    """Score exact-anchor predictions against previously unseen observations.

    Every held-out source must be outside the source IDs embedded in the
    training-derived hypothesis set's question provenance (passed separately
    through the caller's split manifest; source exclusion is also checked by
    this function when the question's source IDs are supplied below).
    """
    if type(context_window) is not int or context_window < 0:
        raise ValueError("context_window must be a non-negative integer")
    items = tuple(heldout_observations)
    ids: set[str] = set()
    for item in items:
        item.validate()
        if item.observation_id in ids:
            raise ValueError("duplicate held-out observation_id")
        ids.add(item.observation_id)

    # The set retains the literal candidate value and original source IDs.
    original_sources = set(hypothesis_set.source_ids)
    if any(item.source_id in original_sources for item in items):
        raise ValueError("held-out sources overlap training sources")
    candidate = hypothesis_set.candidate_value
    pairs = _collect_pairs(items, candidate, context_window)
    results: list[HypothesisHoldoutResult] = []
    baseline_rows: dict[str, list[str]] = {"LEFT_TO_RIGHT": [], "RIGHT_TO_LEFT": []}
    baseline_predictions: dict[str, list[str]] = {"LEFT_TO_RIGHT": [], "RIGHT_TO_LEFT": []}

    for generated in hypothesis_set.proposals:
        kind = generated.rule_kind
        # Anchor/outcome are taken from the exact context evidence recorded
        # at generation time, never inferred from the natural-language claim.
        anchor = generated.anchor_context
        expected = generated.outcome_context
        if kind == "LEFT_TO_RIGHT":
            observed = [(right, oid) for left, right, oid in pairs if left == anchor]
            baseline_rows[kind].extend(right for _, right, _ in pairs)
        elif kind == "RIGHT_TO_LEFT":
            observed = [(left, oid) for left, right, oid in pairs if right == anchor]
            baseline_rows[kind].extend(left for left, _, _ in pairs)
        else:
            raise ValueError("unsupported generated rule kind")

        if not observed:
            status, supports, challenges, reason = "UNKNOWN", 0, 0, "ANCHOR_NOT_OBSERVED"
        else:
            supports = sum(value == expected for value, _ in observed)
            challenges = len(observed) - supports
            if supports and challenges:
                status, reason = "MIXED_SUPPORT_AND_CHALLENGE", ""
            elif supports:
                status, reason = "SUPPORTS", ""
            else:
                status, reason = "CHALLENGES", ""
        results.append(HypothesisHoldoutResult(
            hypothesis_id=generated.hypothesis.hypothesis_id,
            rule_kind=kind,
            anchor=anchor,
            expected_outcome=expected,
            status=status,
            support_count=supports,
            challenge_count=challenges,
            unknown_reason=reason,
            evidence_observation_ids=tuple(sorted({oid for _, oid in observed})),
        ))

    for kind in ("LEFT_TO_RIGHT", "RIGHT_TO_LEFT"):
        values = baseline_rows[kind]
        if not values:
            continue
        counts = {value: values.count(value) for value in set(values)}
        majority = sorted(counts, key=lambda value: (-counts[value], value))[0]
        if kind == "LEFT_TO_RIGHT":
            rows = [right for _, right, _ in pairs]
        else:
            rows = [left for left, _, _ in pairs]
        correct = sum(value == majority for value in rows)
        baseline_predictions[kind] = rows
        baseline_results = BaselineResult(
            rule_kind=kind, majority_outcome=majority,
            evaluated_count=len(rows), correct_count=correct,
            accuracy=correct / len(rows) if rows else 0.0,
        )
        # appended below after loop
        if kind == "LEFT_TO_RIGHT":
            left_baseline = baseline_results
        else:
            right_baseline = baseline_results

    baselines = tuple(
        item for item in (locals().get("left_baseline"), locals().get("right_baseline"))
        if item is not None
    )
    return HeldoutEvaluation(
        question_id=hypothesis_set.question_id,
        candidate_id=candidate,
        heldout_observation_ids=tuple(sorted(ids)),
        heldout_source_ids=tuple(sorted({item.source_id for item in items})),
        hypothesis_results=tuple(results),
        baselines=baselines,
    )


def heldout_evaluation_to_dict(result: HeldoutEvaluation) -> dict:
    return asdict(result)
