"""Prototype 97: partial cue reinstatement without cross-episode blending.

This is a deliberately limited cue-level experiment. It does not reconstruct
natural-language content or claim that matching cues are complete memories.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility


@dataclass(frozen=True)
class EpisodeSpec:
    event_id: str
    cues: tuple[str, ...]


EPISODES = (
    EpisodeSpec("episode-kitchen-rain", ("rain", "roof", "kitchen")),
    EpisodeSpec("episode-window-rain", ("rain", "window", "livingroom")),
)
QUERY_CUES = ("rain", "roof", "window")


def run_experiment(*, cue_strength: float = 0.8, success_threshold: float = 0.4) -> dict:
    if not isinstance(cue_strength, (int, float)) or isinstance(cue_strength, bool) or not 0 <= cue_strength <= 1:
        raise ValueError("cue_strength must be between 0 and 1")
    if not isinstance(success_threshold, (int, float)) or isinstance(success_threshold, bool) or not 0 <= success_threshold <= 1:
        raise ValueError("success_threshold must be between 0 and 1")

    ledger = EpisodeLedger(origin_namespace="nca-prototype-97")
    memory = MemoryAccessibility(ledger, decay_rate=0.02, rehearsal_gain=0.2)
    for spec in EPISODES:
        ledger.append(
            event_id=spec.event_id,
            event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"features": list(spec.cues)},
        )
        memory.encode(
            spec.event_id, cue_signature=spec.cues,
            tick=0, encoding_strength=0.9,
        )

    tick = 10
    candidates = memory.retrieve(
        QUERY_CUES, tick=tick, cue_strength=float(cue_strength),
        limit=len(EPISODES), minimum_score=0.0,
    )
    traces = {trace.event_id: trace for trace in memory.traces}
    rows = []
    for candidate in candidates:
        trace = traces[candidate.event_id]
        episode_cues = tuple(trace.cue_signature)
        query_matches = tuple(cue for cue in QUERY_CUES if cue in episode_cues)
        unreinstated_episode_cues = tuple(cue for cue in episode_cues if cue not in set(QUERY_CUES))
        query_cues_without_match = tuple(cue for cue in QUERY_CUES if cue not in set(episode_cues))
        success = candidate.retrieval_score >= success_threshold
        retrieval_event_id = None
        if success:
            updated = memory.recall(
                candidate.event_id, tick=tick,
                cue_signature=QUERY_CUES, cue_strength=float(cue_strength),
            )
            retrieval_event_id = f"memory-retrieval:{candidate.event_id}:{updated.retrieval_count}"
        rows.append({
            "episode_id": candidate.event_id,
            "activation_score": round(candidate.retrieval_score, 6),
            "cue_similarity": round(candidate.cue_similarity, 6),
            "reinstated_cues": list(query_matches),
            "episode_cues_not_reinstated": list(unreinstated_episode_cues),
            "query_cues_without_match_in_episode": list(query_cues_without_match),
            "successful_recall": success,
            "retrieval_event_id": retrieval_event_id,
            "source_episode_id": candidate.event_id,
            "retrieval_count": memory.traces[
                next(i for i, item in enumerate(memory.traces) if item.event_id == candidate.event_id)
            ].retrieval_count,
        })

    retrieved_event_parents = {
        event.event_id: event.parent_event_ids
        for event in ledger.events
        if event.event_type is EpisodeEventType.MEMORY_RETRIEVAL
    }
    for row in rows:
        event_id = row["retrieval_event_id"]
        row["retrieval_event_parents"] = list(retrieved_event_parents.get(event_id, ())) if event_id else []

    return {
        "experiment": "NCA prototype 97 partial cue reinstatement",
        "protocol": (
            "Two distinct episodes share one cue. A mixed query overlaps each episode "
            "partially. Candidates are evaluated independently; no cue is copied from "
            "one episode into the other."
        ),
        "parameters": {
            "query_cues": list(QUERY_CUES),
            "evaluation_tick": tick,
            "cue_strength": float(cue_strength),
            "success_threshold": float(success_threshold),
            "encoding_strength": 0.9,
            "decay_rate": 0.02,
        },
        "candidates": rows,
        "candidate_count": len(rows),
        "successful_recall_count": sum(row["successful_recall"] for row in rows),
        "retrieval_event_count": len(retrieved_event_parents),
        "cross_episode_cue_transfer": False,
        "interpretation": (
            "The query can partially reinstate cue subsets from multiple episodes. "
            "Each reinstated subset remains attached to its own episode ID; unmatched "
            "episode cues remain unreinstated. This is cue-level provenance, not full "
            "episodic reconstruction or a claim about conscious experience."
        ),
        "limitations": (
            "The cue set is manually specified, and the score is the existing retrieval "
            "heuristic. The experiment does not model perceptual imagery, narrative "
            "completion, false-memory generation, or biological neural dynamics."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
