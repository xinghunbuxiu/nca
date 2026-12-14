"""Memory retrieval initiated by current perception through learned sensory links."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

from nca.attention import AttentionResult
from nca.memory_accessibility import MemoryAccessibility, MemoryCandidate
from nca.sensory_association import SensoryAssociation


@dataclass(frozen=True)
class AssociativeRecallCandidate:
    event_id: str
    retrieval_score: float
    accessibility: float
    current_perceptual_cues: tuple[str, ...]
    associative_memory_cues: tuple[str, ...]
    sensory_association_frame_ids: tuple[str, ...]


@dataclass(frozen=True)
class SensoryAssociativeRecall:
    tick: int
    current_perceptual_signal_ids: tuple[str, ...]
    activated_associative_cues: tuple[str, ...]
    candidates: tuple[AssociativeRecallCandidate, ...]


def retrieve_memories_from_current_perception(
    attention: AttentionResult,
    associations: Iterable[SensoryAssociation],
    memory: MemoryAccessibility,
    *,
    tick: int,
    max_hops: int = 2,
    spread_factor: float = 0.65,
    minimum_activation: float = 0.1,
    candidate_limit: int = 5,
) -> SensoryAssociativeRecall:
    """Spread current attended cues through sensory links, then retrieve traces.

    Retrieved content remains memory evidence, never a claim about the current
    scene. Association edges retain their originating sensory frame IDs.
    """
    if not isinstance(attention, AttentionResult):
        raise TypeError("attention must be an AttentionResult")
    if not isinstance(memory, MemoryAccessibility):
        raise TypeError("memory must be a MemoryAccessibility")
    if not isinstance(tick, int) or isinstance(tick, bool) or tick < 0:
        raise ValueError("tick must be a non-negative integer")
    if not isinstance(max_hops, int) or isinstance(max_hops, bool) or not 0 <= max_hops <= 8:
        raise ValueError("max_hops must be an integer between 0 and 8")
    if not isinstance(spread_factor, (int, float)) or isinstance(spread_factor, bool) or not math.isfinite(spread_factor) or not 0 <= spread_factor <= 1:
        raise ValueError("spread_factor must be between 0 and 1")
    if not isinstance(minimum_activation, (int, float)) or isinstance(minimum_activation, bool) or not math.isfinite(minimum_activation) or not 0 <= minimum_activation <= 1:
        raise ValueError("minimum_activation must be between 0 and 1")
    if not isinstance(candidate_limit, int) or isinstance(candidate_limit, bool) or candidate_limit < 1:
        raise ValueError("candidate_limit must be a positive integer")

    seeds = tuple(item.signal_id for item in attention.attended)
    if any(not isinstance(value, str) or not value.strip() for value in seeds):
        raise ValueError("attended signal IDs must be non-empty")
    if len(seeds) != len(set(seeds)):
        raise ValueError("attended signal IDs must be unique")

    adjacency: dict[str, list[tuple[str, float, tuple[str, ...]]]] = {}
    for edge in tuple(associations):
        if not isinstance(edge, SensoryAssociation):
            raise TypeError("associations must contain SensoryAssociation values")
        if (not isinstance(edge.left_signal_id, str) or not edge.left_signal_id.strip()
                or not isinstance(edge.right_signal_id, str) or not edge.right_signal_id.strip()
                or edge.left_signal_id == edge.right_signal_id):
            raise ValueError("association endpoints must be distinct non-empty IDs")
        if not isinstance(edge.strength, (int, float)) or isinstance(edge.strength, bool) or not math.isfinite(edge.strength) or not 0 <= edge.strength <= 1:
            raise ValueError("association strength must be between 0 and 1")
        if (not isinstance(edge.source_frame_ids, tuple)
                or any(not isinstance(x, str) or not x.strip() for x in edge.source_frame_ids)
                or len(edge.source_frame_ids) != len(set(edge.source_frame_ids))):
            raise ValueError("association source frame IDs must be unique non-empty strings")
        adjacency.setdefault(edge.left_signal_id, []).append(
            (edge.right_signal_id, float(edge.strength), edge.source_frame_ids))
        adjacency.setdefault(edge.right_signal_id, []).append(
            (edge.left_signal_id, float(edge.strength), edge.source_frame_ids))

    activation: dict[str, float] = {cue: 1.0 for cue in seeds}
    paths: dict[str, tuple[str, ...]] = {cue: () for cue in seeds}
    frontier = [(cue, 1.0, 0) for cue in seeds]
    while frontier:
        cue, current_activation, hops = frontier.pop(0)
        if hops >= max_hops:
            continue
        for neighbor, edge_strength, frame_ids in sorted(adjacency.get(cue, ()), key=lambda x: x[0]):
            next_activation = current_activation * edge_strength * float(spread_factor)
            if next_activation < minimum_activation or next_activation <= activation.get(neighbor, -1.0):
                continue
            activation[neighbor] = next_activation
            paths[neighbor] = tuple(dict.fromkeys(paths[cue] + frame_ids))
            frontier.append((neighbor, next_activation, hops + 1))

    associative_cues = tuple(sorted(cue for cue in activation if cue not in set(seeds)))
    retrieval_cues = tuple(dict.fromkeys(seeds + associative_cues))
    if not retrieval_cues:
        return SensoryAssociativeRecall(tick, seeds, (), ())

    retrieved: tuple[MemoryCandidate, ...] = memory.retrieve(
        retrieval_cues, tick=tick, limit=candidate_limit)
    traces = {trace.event_id: trace for trace in memory.traces}
    output = []
    seed_set = set(seeds)
    for candidate in retrieved:
        trace = traces[candidate.event_id]
        current_matches = tuple(cue for cue in trace.cue_signature if cue in seed_set)
        associative_matches = tuple(cue for cue in trace.cue_signature
                                    if cue in activation and cue not in seed_set)
        contributing = sorted(
            associative_matches,
            key=lambda cue: (-activation[cue], cue))
        source_frames = tuple(dict.fromkeys(
            frame_id for cue in contributing for frame_id in paths[cue]))
        output.append(AssociativeRecallCandidate(
            event_id=candidate.event_id,
            retrieval_score=candidate.retrieval_score,
            accessibility=candidate.accessibility,
            current_perceptual_cues=current_matches,
            associative_memory_cues=associative_matches,
            sensory_association_frame_ids=source_frames,
        ))
    return SensoryAssociativeRecall(
        tick=tick,
        current_perceptual_signal_ids=seeds,
        activated_associative_cues=associative_cues,
        candidates=tuple(output),
    )
