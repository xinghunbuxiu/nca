"""Low-compute distributional boundary learner for raw Chinese text.

The learner discovers recurring variable-length substrings from unlabeled raw
observations. It combines internal cohesion (minimum split PMI) with left/right
context entropy. It preserves overlapping hypotheses and never commits a
single segmentation. This is lexical-boundary candidate induction, not
semantic understanding or a calibrated word-boundary classifier.
"""
from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import log2
from typing import Mapping


@dataclass(frozen=True)
class BoundaryCandidate:
    surface: str
    occurrence_count: int
    distinct_observation_count: int
    cohesion: float
    left_entropy: float
    right_entropy: float
    score: float
    occurrences: tuple[tuple[str, int, int], ...]

    def to_dict(self) -> dict:
        return {
            "surface": self.surface,
            "occurrence_count": self.occurrence_count,
            "distinct_observation_count": self.distinct_observation_count,
            "cohesion": self.cohesion,
            "left_entropy": self.left_entropy,
            "right_entropy": self.right_entropy,
            "score": self.score,
            "occurrences": [
                {"observation_id": oid, "start": start, "end": end}
                for oid, start, end in self.occurrences
            ],
            "status": "CANDIDATE",
        }


def _entropy(values: list[str]) -> float:
    if not values:
        return 0.0
    counts = Counter(values)
    total = len(values)
    return -sum((count / total) * log2(count / total)
                for count in counts.values())


def _stable_id(surface: str) -> str:
    return "boundary-" + hashlib.sha256(surface.encode("utf-8")).hexdigest()[:16]


class DistributionalBoundaryLearner:
    """Unsupervised candidate learner; input contains only IDs and raw text."""

    def __init__(
        self,
        *,
        min_length: int = 2,
        max_length: int = 5,
        min_occurrences: int = 3,
        min_distinct_observations: int = 2,
        min_cohesion: float = 0.0,
        max_candidates: int = 256,
        context_entropy_mode: str = "sum",
    ) -> None:
        integer_values = {
            "min_length": min_length,
            "max_length": max_length,
            "min_occurrences": min_occurrences,
            "min_distinct_observations": min_distinct_observations,
            "max_candidates": max_candidates,
        }
        if any(type(value) is not int for value in integer_values.values()):
            raise ValueError("integer options must be integers")
        if (min_length < 2 or max_length < min_length
                or min_occurrences < 1 or min_distinct_observations < 1
                or max_candidates < 1):
            raise ValueError("invalid learner bounds")
        if (isinstance(min_cohesion, bool)
                or not isinstance(min_cohesion, (int, float))):
            raise ValueError("min_cohesion must be numeric")
        self.min_length = min_length
        self.max_length = max_length
        self.min_occurrences = min_occurrences
        self.min_distinct_observations = min_distinct_observations
        self.min_cohesion = float(min_cohesion)
        if context_entropy_mode not in {"sum", "harmonic"}:
            raise ValueError("context_entropy_mode must be 'sum' or 'harmonic'")
        self.max_candidates = max_candidates
        self.context_entropy_mode = context_entropy_mode

    @staticmethod
    def _cohesion(surface: str, counts: Counter[str], total_chars: int) -> float:
        values = []
        for split in range(1, len(surface)):
            left, right = surface[:split], surface[split:]
            denominator = counts[left] * counts[right]
            if denominator <= 0 or counts[surface] <= 0:
                return float("-inf")
            values.append(log2((counts[surface] * total_chars) / denominator))
        return min(values) if values else float("-inf")

    def fit(self, observations: Mapping[str, str]) -> tuple[BoundaryCandidate, ...]:
        if not isinstance(observations, Mapping) or not observations:
            raise ValueError("observations must be a non-empty ID-to-text mapping")
        normalized = {}
        for observation_id, text in observations.items():
            if (not isinstance(observation_id, str) or not observation_id.strip()
                    or not isinstance(text, str) or not text):
                raise ValueError("observation IDs and raw text must be non-empty strings")
            normalized[observation_id] = text

        counts: Counter[str] = Counter()
        occurrence_rows: dict[str, list[tuple[str, int, int, str, str]]] = defaultdict(list)
        total_chars = sum(len(text) for text in normalized.values())
        for observation_id, text in sorted(normalized.items()):
            for start in range(len(text)):
                upper = min(self.max_length, len(text) - start)
                for length in range(1, upper + 1):
                    surface = text[start:start + length]
                    counts[surface] += 1
                    if length < self.min_length:
                        continue
                    end = start + length
                    left = text[start - 1] if start else "<BOS>"
                    right = text[end] if end < len(text) else "<EOS>"
                    occurrence_rows[surface].append(
                        (observation_id, start, end, left, right)
                    )

        candidates = []
        for surface, rows in occurrence_rows.items():
            distinct = len({row[0] for row in rows})
            if (len(rows) < self.min_occurrences
                    or distinct < self.min_distinct_observations):
                continue
            cohesion = self._cohesion(surface, counts, total_chars)
            if cohesion < self.min_cohesion:
                continue
            left_entropy = _entropy([row[3] for row in rows])
            right_entropy = _entropy([row[4] for row in rows])
            # Score is a ranking heuristic, not a probability or confidence.
            if self.context_entropy_mode == "sum":
                context_term = left_entropy + right_entropy
            else:
                entropy_sum = left_entropy + right_entropy
                context_term = (
                    2.0 * left_entropy * right_entropy / entropy_sum
                    if entropy_sum > 0.0 else 0.0
                )
            score = (
                cohesion
                + 0.5 * context_term
                + 0.1 * log2(1 + distinct)
            )
            occurrences = tuple(
                (oid, start, end)
                for oid, start, end, _, _ in sorted(
                    rows, key=lambda row: (row[0], row[1], row[2])
                )
            )
            candidates.append(BoundaryCandidate(
                surface=surface,
                occurrence_count=len(rows),
                distinct_observation_count=distinct,
                cohesion=cohesion,
                left_entropy=left_entropy,
                right_entropy=right_entropy,
                score=score,
                occurrences=occurrences,
            ))

        candidates.sort(
            key=lambda item: (
                -item.score, -item.distinct_observation_count,
                -item.occurrence_count, -len(item.surface), item.surface,
            )
        )
        return tuple(candidates[:self.max_candidates])

    def predict_occurrences(
        self, text: str, candidates: tuple[BoundaryCandidate, ...]
    ) -> tuple[tuple[int, int, str], ...]:
        """Project all matching hypotheses; overlaps are intentionally retained."""
        if not isinstance(text, str):
            raise ValueError("text must be a string")
        found = set()
        for candidate in candidates:
            start = 0
            while True:
                position = text.find(candidate.surface, start)
                if position < 0:
                    break
                found.add((position, position + len(candidate.surface), candidate.surface))
                start = position + 1
        return tuple(sorted(found, key=lambda row: (row[0], row[1], row[2])))

    @staticmethod
    def candidate_id(candidate: BoundaryCandidate) -> str:
        return _stable_id(candidate.surface)
