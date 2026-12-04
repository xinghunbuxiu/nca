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

    def validate(self) -> None:
        for name in ("min_length", "max_length", "min_occurrences", "context_window", "min_distinct_observations", "min_distinct_sources", "min_distinct_content_hashes"):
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
        if (
            len(occurrences) < config.min_occurrences
            or distinct_observation_count < config.min_distinct_observations
            or distinct_source_count < config.min_distinct_sources
            or distinct_content_count < config.min_distinct_content_hashes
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
