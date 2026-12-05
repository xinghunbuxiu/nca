"""Unsupervised raw-substring candidate discovery for SEGMENTATION-01 v2.

This is a bounded statistical candidate generator, not a semantic model or
proof of language understanding. It receives only public raw observations.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from math import log2
from typing import Sequence

from nca.segmentation01_fixture_v2 import PublicDataset


@dataclass(frozen=True)
class ExpressionCandidate:
    surface: str
    occurrence_count: int
    distinct_observation_count: int
    left_context_diversity: int
    right_context_diversity: int
    left_context_entropy: float
    right_context_entropy: float
    evidence_observation_ids: tuple[str, ...]
    score: float

    def to_dict(self) -> dict:
        return {
            "surface": self.surface,
            "occurrence_count": self.occurrence_count,
            "distinct_observation_count": self.distinct_observation_count,
            "left_context_diversity": self.left_context_diversity,
            "right_context_diversity": self.right_context_diversity,
            "left_context_entropy": self.left_context_entropy,
            "right_context_entropy": self.right_context_entropy,
            "evidence_observation_ids": list(self.evidence_observation_ids),
            "score": self.score,
            "status": "CANDIDATE",
        }


@dataclass(frozen=True)
class CandidateDiscoveryResult:
    candidates: tuple[ExpressionCandidate, ...]
    predictions: dict[str, tuple[tuple[int, int], ...]]
    unknown_reasons: dict[str, str]

    def to_dict(self) -> dict:
        return {
            "candidates": [item.to_dict() for item in self.candidates],
            "predictions": {
                oid: [list(span) for span in spans]
                for oid, spans in self.predictions.items()
            },
            "unknown_reasons": dict(self.unknown_reasons),
            "method": "raw_substring_context_diversity_v1",
            "uses_external_lexicon": False,
            "uses_pretrained_model": False,
        }


def _entropy(values: Sequence[str]) -> float:
    if not values:
        return 0.0
    counts: dict[str, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    total = len(values)
    return -sum(
        (count / total) * log2(count / total)
        for count in counts.values()
    )


def discover_expression_candidates(
    training: PublicDataset,
    heldout: PublicDataset,
    *,
    min_length: int = 1,
    max_length: int = 5,
    min_occurrences: int = 3,
    min_distinct_observations: int = 2,
    min_left_context_diversity: int = 2,
    min_right_context_diversity: int = 2,
    max_candidates: int = 64,
) -> CandidateDiscoveryResult:
    """Infer repeated variable-length candidates and project them to held-out text."""
    if type(min_length) is not int or min_length < 1:
        raise ValueError("min_length must be a positive integer")
    if type(max_length) is not int or max_length < min_length:
        raise ValueError("max_length must be >= min_length")
    if type(min_occurrences) is not int or min_occurrences < 1:
        raise ValueError("min_occurrences must be a positive integer")
    if type(min_distinct_observations) is not int or min_distinct_observations < 1:
        raise ValueError("min_distinct_observations must be a positive integer")
    if max_candidates < 1:
        raise ValueError("max_candidates must be positive")

    train_ids = [row.observation_id for row in training.observations]
    heldout_ids = [row.observation_id for row in heldout.observations]
    if len(train_ids) != len(set(train_ids)) or len(heldout_ids) != len(set(heldout_ids)):
        raise ValueError("observation IDs must be unique within each split")
    if set(train_ids) & set(heldout_ids):
        raise ValueError("training and held-out IDs must be disjoint")

    stats: dict[str, dict] = {}
    for row in training.observations:
        text = row.text
        for start in range(len(text)):
            for end in range(start + min_length, min(len(text), start + max_length) + 1):
                surface = text[start:end]
                item = stats.setdefault(surface, {
                    "count": 0, "ids": set(), "left": [], "right": [],
                })
                item["count"] += 1
                item["ids"].add(row.observation_id)
                item["left"].append(text[start - 1] if start else "<BOS>")
                item["right"].append(text[end] if end < len(text) else "<EOS>")

    candidates = []
    for surface, item in stats.items():
        left_diversity = len(set(item["left"]))
        right_diversity = len(set(item["right"]))
        distinct_count = len(item["ids"])
        if (item["count"] < min_occurrences
                or distinct_count < min_distinct_observations
                or left_diversity < min_left_context_diversity
                or right_diversity < min_right_context_diversity):
            continue
        left_entropy = _entropy(item["left"])
        right_entropy = _entropy(item["right"])
        score = (
            distinct_count * min(left_diversity, right_diversity)
            + 0.25 * (left_entropy + right_entropy)
            + 0.01 * item["count"]
        )
        candidates.append(ExpressionCandidate(
            surface=surface,
            occurrence_count=item["count"],
            distinct_observation_count=distinct_count,
            left_context_diversity=left_diversity,
            right_context_diversity=right_diversity,
            left_context_entropy=left_entropy,
            right_context_entropy=right_entropy,
            evidence_observation_ids=tuple(sorted(item["ids"])),
            score=score,
        ))

    candidates.sort(key=lambda item: (-item.score, -len(item.surface), item.surface))
    selected = tuple(candidates[:max_candidates])
    predictions: dict[str, tuple[tuple[int, int], ...]] = {}
    unknown_reasons: dict[str, str] = {}
    for row in heldout.observations:
        spans = set()
        for candidate in selected:
            start = 0
            while True:
                found = row.text.find(candidate.surface, start)
                if found < 0:
                    break
                spans.add((found, found + len(candidate.surface)))
                start = found + 1
        predictions[row.observation_id] = tuple(sorted(spans))
        if not spans:
            unknown_reasons[row.observation_id] = "NO_SUPPORTED_REPEATED_CONTEXT_CANDIDATE"

    return CandidateDiscoveryResult(selected, predictions, unknown_reasons)
