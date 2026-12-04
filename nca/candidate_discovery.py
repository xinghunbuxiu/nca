"""Domain-neutral discovery of repeated surface patterns in raw observations.

This module proposes traceable candidates only. It does not infer words, meaning,
concepts, truth, or semantic equivalence.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from nca.cognition import Observation


@dataclass(frozen=True)
class CandidateDiscoveryConfig:
    min_length: int = 2
    max_length: int = 8
    min_occurrences: int = 2
    context_window: int = 2
    min_distinct_observations: int = 2
    min_distinct_sources: int = 1
    min_distinct_content_hashes: int = 1
    min_distinct_content_families: int = 1
    near_duplicate_jaccard_threshold: float = 0.90
    near_duplicate_shingle_size: int = 5

    def validate(self) -> None:
        for name in ("min_length", "max_length", "min_occurrences", "context_window", "min_distinct_observations", "min_distinct_sources", "min_distinct_content_hashes", "min_distinct_content_families", "near_duplicate_shingle_size"):
            value = getattr(self, name)
            if type(value) is not int:
                raise ValueError(f"{name} must be an integer")
        if self.min_length < 1:
            raise ValueError("min_length must be positive")
        if self.max_length < self.min_length:
            raise ValueError("max_length must be >= min_length")
        if self.min_occurrences < 2:
            raise ValueError("min_occurrences must be >= 2")
        if self.context_window < 0:
            raise ValueError("context_window must be non-negative")
        if self.min_distinct_observations < 1:
            raise ValueError("min_distinct_observations must be positive")
        if self.min_distinct_sources < 1:
            raise ValueError("min_distinct_sources must be positive")
        if self.min_distinct_content_hashes < 1:
            raise ValueError("min_distinct_content_hashes must be positive")
        if self.min_distinct_content_families < 1:
            raise ValueError("min_distinct_content_families must be positive")
        if not isinstance(self.near_duplicate_jaccard_threshold, (int, float)) or isinstance(self.near_duplicate_jaccard_threshold, bool):
            raise ValueError("near_duplicate_jaccard_threshold must be numeric")
        if not 0.0 < self.near_duplicate_jaccard_threshold <= 1.0:
            raise ValueError("near_duplicate_jaccard_threshold must be in (0, 1]")
        if self.near_duplicate_shingle_size < 1:
            raise ValueError("near_duplicate_shingle_size must be positive")


@dataclass(frozen=True)
class CandidateOccurrence:
    observation_id: str
    source_id: str
    content_sha256: str
    start: int
    end: int
    left_context: str
    right_context: str


@dataclass(frozen=True)
class PatternCandidate:
    candidate_id: str
    value: str
    occurrences: tuple[CandidateOccurrence, ...]
    occurrence_count: int
    distinct_left_contexts: int
    distinct_right_contexts: int
    status: str = "CANDIDATE"
    evidence_kind: str = "REPEATED_SURFACE_PATTERN"

    def to_dict(self) -> dict:
        result = asdict(self)
        result["occurrences"] = [asdict(item) for item in self.occurrences]
        return result


def _content_family_ids(observations: tuple[Observation, ...], config: CandidateDiscoveryConfig) -> dict[str, int]:
    """Group near-duplicate whole observations by character-shingle Jaccard.

    Connected components are deliberately conservative and transitive: if A
    resembles B and B resembles C, all three belong to one family. This is a
    surface-similarity heuristic, not semantic equivalence or source identity.
    """
    parent = list(range(len(observations)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left: int, right: int) -> None:
        a, b = find(left), find(right)
        if a != b:
            parent[max(a, b)] = min(a, b)

    def shingles(content: str) -> set[str]:
        size = min(config.near_duplicate_shingle_size, len(content))
        if size == 0:
            return set()
        return {content[i:i + size] for i in range(len(content) - size + 1)}

    sets = [shingles(item.content) for item in observations]
    for i in range(len(observations)):
        for j in range(i + 1, len(observations)):
            left, right = sets[i], sets[j]
            if not left or not right:
                continue
            similarity = len(left & right) / len(left | right)
            if similarity >= config.near_duplicate_jaccard_threshold:
                union(i, j)

    roots = sorted({find(i) for i in range(len(observations))})
    root_ids = {root: family_id for family_id, root in enumerate(roots)}
    return {
        item.observation_id: root_ids[find(index)]
        for index, item in enumerate(observations)
    }


def discover_candidates(
    observations: Iterable[Observation],
    config: CandidateDiscoveryConfig = CandidateDiscoveryConfig(),
) -> tuple[PatternCandidate, ...]:
    """Discover repeated substrings without reading labels or external lexicons.

    Offsets are Python Unicode code-point indices, matching Observation spans.
    Every overlapping occurrence is retained. Identical text from distinct
    sources remains separately attributable.
    """
    config.validate()
    items = tuple(observations)
    seen_ids: set[str] = set()
    for observation in items:
        observation.validate()
        if observation.observation_id in seen_ids:
            raise ValueError("duplicate observation_id in discovery input")
        seen_ids.add(observation.observation_id)

    content_families = _content_family_ids(items, config)
    grouped: dict[str, list[CandidateOccurrence]] = {}
    for observation in items:
        content = observation.content
        upper = min(config.max_length, len(content))
        for start in range(len(content)):
            for length in range(config.min_length, upper + 1):
                end = start + length
                if end > len(content):
                    break
                value = content[start:end]
                left_start = max(0, start - config.context_window)
                right_end = min(len(content), end + config.context_window)
                occurrence = CandidateOccurrence(
                    observation_id=observation.observation_id,
                    source_id=observation.source_id,
                    content_sha256=observation.content_sha256,
                    start=start,
                    end=end,
                    left_context=content[left_start:start],
                    right_context=content[end:right_end],
                )
                grouped.setdefault(value, []).append(occurrence)

    candidates: list[PatternCandidate] = []
    for value, occurrences in grouped.items():
        distinct_observation_count = len({item.observation_id for item in occurrences})
        distinct_source_count = len({item.source_id for item in occurrences})
        distinct_content_count = len({item.content_sha256 for item in occurrences})
        distinct_content_family_count = len({
            content_families[item.observation_id] for item in occurrences
        })
        if (
            len(occurrences) < config.min_occurrences
            or distinct_observation_count < config.min_distinct_observations
            or distinct_source_count < config.min_distinct_sources
            or distinct_content_count < config.min_distinct_content_hashes
            or distinct_content_family_count < config.min_distinct_content_families
        ):
            continue
        occurrences.sort(key=lambda item: (item.observation_id, item.start, item.end))
        identity = json.dumps(
            {"kind": "REPEATED_SURFACE_PATTERN", "value": value},
            ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        )
        candidate_id = "pat-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        candidates.append(PatternCandidate(
            candidate_id=candidate_id,
            value=value,
            occurrences=tuple(occurrences),
            occurrence_count=len(occurrences),
            distinct_left_contexts=len({item.left_context for item in occurrences}),
            distinct_right_contexts=len({item.right_context for item in occurrences}),
        ))

    candidates.sort(key=lambda item: (-item.occurrence_count, len(item.value), item.value))
    return tuple(candidates)
