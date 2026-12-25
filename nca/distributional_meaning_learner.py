"""Low-compute distributional meaning hypotheses from raw contexts.

This module builds PPMI context vectors for supplied surface candidates. It
learns contextual similarity, not dictionary definitions, truth, or full
sentence meaning. Candidate surfaces are expected to come from an upstream
boundary-discovery stage; no semantic labels are consumed.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from math import log2, sqrt
from typing import Mapping, Sequence


class DistributionalMeaningLearner:
    """Learn context-vector similarities from raw observations and candidates."""

    def __init__(self, *, min_occurrences: int = 2, window_radius: int = 3) -> None:
        if type(min_occurrences) is not int or min_occurrences < 1:
            raise ValueError("min_occurrences must be a positive integer")
        self.min_occurrences = min_occurrences
        self._vectors: dict[str, dict[str, float]] = {}
        self._occurrences: dict[str, int] = {}
        self._fitted = False

    def fit(
        self, observations: Mapping[str, str], candidates: Sequence[str]
    ) -> dict:
        if not isinstance(observations, Mapping) or not observations:
            raise ValueError("observations must be a non-empty ID-to-text mapping")
        normalized: dict[str, str] = {}
        for observation_id, text in observations.items():
            if (not isinstance(observation_id, str) or not observation_id.strip()
                    or not isinstance(text, str) or not text):
                raise ValueError("observation IDs and raw text must be non-empty")
            normalized[observation_id] = text
        if isinstance(candidates, (str, bytes)) or not isinstance(candidates, Sequence) or not candidates:
            raise ValueError("candidates must be a non-empty sequence of surfaces")
        surfaces = tuple(candidates)
        if any(not isinstance(value, str) or not value for value in surfaces):
            raise ValueError("candidate surfaces must be non-empty strings")
        if len(surfaces) != len(set(surfaces)):
            raise ValueError("candidate surfaces must be unique")

        cooccurrence: dict[str, Counter[str]] = {
            surface: Counter() for surface in surfaces
        }
        occurrence_counts: Counter[str] = Counter()
        for observation_id, text in sorted(normalized.items()):
            for surface in surfaces:
                start = 0
                while True:
                    position = text.find(surface, start)
                    if position < 0:
                        break
                    end = position + len(surface)
                    left = text[position - 1] if position > 0 else "<BOS>"
                    right = text[end] if end < len(text) else "<EOS>"
                    cooccurrence[surface][f"L:{left}"] += 1
                    cooccurrence[surface][f"R:{right}"] += 1
                    occurrence_counts[surface] += 1
                    start = position + 1

        eligible = {
            surface: counts for surface, counts in cooccurrence.items()
            if occurrence_counts[surface] >= self.min_occurrences
        }
        context_totals: Counter[str] = Counter()
        token_totals: Counter[str] = Counter()
        total_events = 0
        for surface, counts in eligible.items():
            token_totals[surface] = sum(counts.values())
            context_totals.update(counts)
            total_events += sum(counts.values())

        vectors: dict[str, dict[str, float]] = {}
        for surface, counts in eligible.items():
            vector: dict[str, float] = {}
            for context, count in counts.items():
                denominator = token_totals[surface] * context_totals[context]
                if denominator <= 0 or total_events <= 0:
                    continue
                ppmi = max(0.0, log2((count * total_events) / denominator))
                if ppmi > 0.0:
                    vector[context] = ppmi
            vectors[surface] = vector

        self._vectors = vectors
        self._occurrences = dict(occurrence_counts)
        self._fitted = True
        return {
            "candidate_count": len(surfaces),
            "eligible_count": len(eligible),
            "unknown_candidates": sorted(set(surfaces) - set(eligible)),
            "occurrence_counts": dict(sorted(occurrence_counts.items())),
            "context_feature_count": len(context_totals),
            "window_radius": self.window_radius,\n            "representation": f"offset-aware-character-window-PPMI-radius-{self.window_radius}",
        }

    @staticmethod
    def _cosine(left: Mapping[str, float], right: Mapping[str, float]) -> float:
        if not left or not right:
            return 0.0
        common = set(left) | set(right)
        dot = sum(left.get(key, 0.0) * right.get(key, 0.0) for key in common)
        left_norm = sqrt(sum(value * value for value in left.values()))
        right_norm = sqrt(sum(value * value for value in right.values()))
        if left_norm == 0.0 or right_norm == 0.0:
            return 0.0
        return dot / (left_norm * right_norm)

    def similarity(self, left: str, right: str) -> dict:
        if not self._fitted:
            raise ValueError("fit must be called before similarity")
        if left not in self._vectors or right not in self._vectors:
            return {"status": "UNKNOWN", "left": left, "right": right, "similarity": None}
        return {
            "status": "KNOWN",
            "left": left,
            "right": right,
            "similarity": self._cosine(self._vectors[left], self._vectors[right]),
        }

    def neighbors(self, surface: str, *, limit: int = 5) -> dict:
        if not self._fitted:
            raise ValueError("fit must be called before neighbors")
        if type(limit) is not int or limit < 1:
            raise ValueError("limit must be a positive integer")
        if surface not in self._vectors:
            return {"status": "UNKNOWN", "surface": surface, "neighbors": []}
        ranked = [
            (other, self._cosine(self._vectors[surface], vector))
            for other, vector in self._vectors.items() if other != surface
        ]
        ranked.sort(key=lambda row: (-row[1], row[0]))
        return {
            "status": "KNOWN",
            "surface": surface,
            "neighbors": [
                {"surface": other, "similarity": score}
                for other, score in ranked[:limit]
            ],
        }
