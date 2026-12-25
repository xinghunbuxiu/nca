"""Unsupervised span proposals around supplied predicate hypotheses.

This module discovers candidate argument spans from raw text without an entity
inventory. It does not assign semantic roles or claim that a proposed span is
an argument. Predicate hypotheses remain externally supplied in this version.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from math import log2
from typing import Mapping, Sequence


class AutonomousArgumentCandidateLearner:
    def __init__(self, *, max_argument_length: int = 3, window_radius: int = 6,
                 min_surface_observations: int = 1) -> None:
        if type(max_argument_length) is not int or max_argument_length < 1:
            raise ValueError("max_argument_length must be positive")
        if type(window_radius) is not int or window_radius < 1:
            raise ValueError("window_radius must be positive")
        if type(min_surface_observations) is not int or min_surface_observations < 1:
            raise ValueError("min_surface_observations must be positive")
        self.max_argument_length = max_argument_length
        self.window_radius = window_radius
        self.min_surface_observations = min_surface_observations
        self._surface_support: Counter[str] = Counter()
        self._fitted = False

    @staticmethod
    def _valid_surface(value: str) -> bool:
        return bool(value) and not any(ch.isspace() or ch in "，。！？；：、,.!?;:" for ch in value)

    def fit(self, observations: Mapping[str, str], *,
            predicates: Sequence[str]) -> dict:
        if not isinstance(observations, Mapping) or not observations:
            raise ValueError("observations must be a non-empty mapping")
        if isinstance(predicates, (str, bytes)) or not predicates:
            raise ValueError("predicates must be a non-empty sequence")
        if any(not isinstance(p, str) or not p for p in predicates):
            raise ValueError("predicates must contain non-empty strings")
        support: dict[str, set[str]] = defaultdict(set)
        for oid, text in observations.items():
            if not isinstance(oid, str) or not oid.strip() or not isinstance(text, str) or not text:
                raise ValueError("observation IDs and raw text must be non-empty")
            for predicate in predicates:
                start = 0
                while True:
                    pos = text.find(predicate, start)
                    if pos < 0:
                        break
                    end = pos + len(predicate)
                    lo, hi = max(0, pos-self.window_radius), min(len(text), end+self.window_radius)
                    for a in range(lo, hi):
                        for length in range(1, self.max_argument_length+1):
                            b = a + length
                            if b > hi or (a < end and pos < b):
                                continue
                            surface = text[a:b]
                            if self._valid_surface(surface):
                                support[surface].add(oid)
                    start = pos + 1
        self._surface_support = Counter({
            s: len(ids) for s, ids in support.items()
            if len(ids) >= self.min_surface_observations
        })
        self._predicates = tuple(predicates)
        self._fitted = True
        return {
            "training_observation_count": len(observations),
            "predicate_hypotheses": list(self._predicates),
            "candidate_surface_count": len(self._surface_support),
            "entity_inventory_used": False,
            "semantic_role_labels_used": False,
        }

    def propose(self, observation_id: str, raw_text: str, *,
                predicates: Sequence[str] | None = None, top_k: int = 20) -> dict:
        if not self._fitted:
            raise ValueError("fit must be called before propose")
        if not isinstance(observation_id, str) or not observation_id.strip():
            raise ValueError("observation_id must be non-empty")
        if not isinstance(raw_text, str) or not raw_text:
            raise ValueError("raw_text must be non-empty")
        if type(top_k) is not int or top_k < 1:
            raise ValueError("top_k must be positive")
        active = tuple(predicates) if predicates is not None else self._predicates
        rows = {}
        for predicate in active:
            start = 0
            while True:
                pos = raw_text.find(predicate, start)
                if pos < 0:
                    break
                end = pos + len(predicate)
                lo, hi = max(0, pos-self.window_radius), min(len(raw_text), end+self.window_radius)
                for a in range(lo, hi):
                    for length in range(1, self.max_argument_length+1):
                        b = a + length
                        if b > hi or (a < end and pos < b):
                            continue
                        surface = raw_text[a:b]
                        if not self._valid_surface(surface):
                            continue
                        distance = min(abs(pos-b), abs(a-end))
                        support = self._surface_support.get(surface, 0)
                        # Ranking heuristic only: recurrent spans gain support;
                        # 2-char spans receive a weak prior, not a word label.
                        score = (log2(1+support) + 0.25*(length == 2)
                                 - 0.08*distance - 0.15*max(0, length-2))
                        key = (a, b, surface, predicate, pos, end)
                        rows[key] = {
                            "observation_id": observation_id, "surface": surface,
                            "start": a, "end": b, "predicate": predicate,
                            "predicate_start": pos, "predicate_end": end,
                            "relative_side": "LEFT" if b <= pos else "RIGHT",
                            "distance_to_predicate": distance,
                            "training_observation_support": support,
                            "score": round(score, 6),
                        }
                start = pos + 1
        candidates = sorted(rows.values(), key=lambda x: (
            -x["score"], x["start"], x["end"], x["surface"]))
        return {
            "observation_id": observation_id,
            "raw_text": raw_text,
            "candidate_count": len(candidates),
            "candidates": candidates[:top_k],
            "all_candidate_spans": candidates,
            "interpretation": "UNLABELED_SPAN_PROPOSALS_NOT_CONFIRMED_ARGUMENTS",
        }
