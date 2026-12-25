"""Occurrence-level distributional context grouping; clusters are hypotheses, not senses."""
from __future__ import annotations
from collections import Counter
from math import sqrt
from typing import Mapping, Sequence

class DistributionalMeaningLearner:
    def __init__(self, *, min_occurrences: int = 2, window_radius: int = 3, cluster_threshold: float = 0.55) -> None:
        if type(min_occurrences) is not int or min_occurrences < 1: raise ValueError("min_occurrences must be a positive integer")
        if type(window_radius) is not int or window_radius < 1: raise ValueError("window_radius must be a positive integer")
        if not isinstance(cluster_threshold, (int, float)) or not 0.0 <= cluster_threshold <= 1.0: raise ValueError("cluster_threshold must be between 0 and 1")
        self.min_occurrences, self.window_radius = min_occurrences, window_radius
        self.cluster_threshold = float(cluster_threshold)
        self._vectors, self._occurrences, self._usage_clusters = {}, {}, {}
        self._fitted = False

    @staticmethod
    def _cosine(a: Mapping[str, float], b: Mapping[str, float]) -> float:
        keys = set(a) | set(b)
        dot = sum(a.get(k, 0.0) * b.get(k, 0.0) for k in keys)
        na = sqrt(sum(v*v for v in a.values())); nb = sqrt(sum(v*v for v in b.values()))
        return dot/(na*nb) if na and nb else 0.0

    def _context(self, text: str, start: int, end: int) -> dict[str, float]:
        result = {}
        for d in range(1, self.window_radius + 1):
            li, ri = start-d, end+d-1
            result[f"L{d}:{text[li] if li >= 0 else '<BOS>'}"] = 1.0
            result[f"R{d}:{text[ri] if ri < len(text) else '<EOS>'}"] = 1.0
        return result

    def _cluster(self, uses: list[tuple[str, dict[str, float]]]) -> list[list[str]]:
        groups: list[list[int]] = []
        for i, (_, vector) in enumerate(uses):
            eligible = []
            for gi, group in enumerate(groups):
                score = min(self._cosine(vector, uses[j][1]) for j in group)
                if score >= self.cluster_threshold: eligible.append((score, gi))
            if eligible:
                _, gi = max(eligible, key=lambda x: (x[0], -x[1])); groups[gi].append(i)
            else: groups.append([i])
        return [[uses[i][0] for i in group] for group in groups]

    def fit(self, observations: Mapping[str, str], candidates: Sequence[str]) -> dict:
        if not isinstance(observations, Mapping) or not observations: raise ValueError("observations must be a non-empty ID-to-text mapping")
        for oid, text in observations.items():
            if not isinstance(oid, str) or not oid.strip() or not isinstance(text, str) or not text: raise ValueError("observation IDs and raw text must be non-empty")
        if isinstance(candidates, (str, bytes)) or not isinstance(candidates, Sequence) or not candidates: raise ValueError("candidates must be a non-empty sequence of surfaces")
        surfaces = tuple(candidates)
        if any(not isinstance(s, str) or not s for s in surfaces): raise ValueError("candidate surfaces must be non-empty strings")
        if len(surfaces) != len(set(surfaces)): raise ValueError("candidate surfaces must be unique")
        uses_by_surface, counts = {}, Counter()
        for surface in surfaces:
            uses = []
            for oid, text in sorted(observations.items()):
                start = 0
                while True:
                    pos = text.find(surface, start)
                    if pos < 0: break
                    uses.append((f"{oid}:{pos}", self._context(text, pos, pos+len(surface))))
                    counts[surface] += 1; start = pos+1
            if counts[surface] >= self.min_occurrences: uses_by_surface[surface] = uses
        aggregate, clusters = {}, {}
        for surface, uses in uses_by_surface.items():
            totals = Counter()
            for _, vec in uses: totals.update(vec)
            aggregate[surface] = dict(totals); clusters[surface] = self._cluster(uses)
        self._vectors, self._occurrences, self._usage_clusters = aggregate, dict(counts), clusters
        self._fitted = True
        return {"candidate_count":len(surfaces),"eligible_count":len(uses_by_surface),
                "unknown_candidates":sorted(set(surfaces)-set(uses_by_surface)),
                "occurrence_counts":dict(sorted(counts.items())),
                "context_feature_count":len({k for uses in uses_by_surface.values() for _,v in uses for k in v}),
                "window_radius":self.window_radius,"cluster_threshold":self.cluster_threshold,
                "representation":"occurrence-level-offset-character-context"}

    def similarity(self, left: str, right: str) -> dict:
        if not self._fitted: raise ValueError("fit must be called before similarity")
        if left not in self._vectors or right not in self._vectors: return {"status":"UNKNOWN","left":left,"right":right,"similarity":None}
        return {"status":"KNOWN","left":left,"right":right,"similarity":self._cosine(self._vectors[left],self._vectors[right])}

    def neighbors(self, surface: str, *, limit: int = 5) -> dict:
        if not self._fitted: raise ValueError("fit must be called before neighbors")
        if type(limit) is not int or limit < 1: raise ValueError("limit must be a positive integer")
        if surface not in self._vectors: return {"status":"UNKNOWN","surface":surface,"neighbors":[]}
        ranked = [(s,self._cosine(self._vectors[surface],v)) for s,v in self._vectors.items() if s != surface]
        ranked.sort(key=lambda x:(-x[1],x[0]))
        return {"status":"KNOWN","surface":surface,"neighbors":[{"surface":s,"similarity":v} for s,v in ranked[:limit]]}

    def usage_clusters(self, surface: str) -> dict:
        if not self._fitted: raise ValueError("fit must be called before usage_clusters")
        if surface not in self._usage_clusters: return {"status":"UNKNOWN","surface":surface,"clusters":[]}
        return {"status":"KNOWN","surface":surface,"clusters":[{"cluster_id":i,"occurrence_ids":ids} for i,ids in enumerate(self._usage_clusters[surface])]}
