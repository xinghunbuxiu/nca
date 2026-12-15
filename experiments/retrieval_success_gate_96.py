"""Prototype 96: separate candidate activation from successful recall.

This is an experimental decision gate around the existing retrieval scorer.
It does not alter MemoryAccessibility or claim a biological threshold.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility


QUERY_CUES = ("rain", "roof", "indoor")
MEMORY_CUES = ("rain", "roof", "kitchen")


@dataclass(frozen=True)
class Condition:
    cue_strength: float
    threshold: float = 0.25


def run_trial(condition: Condition, *, tick: int = 30) -> dict:
    ledger = EpisodeLedger(origin_namespace=f"nca-96-{condition.cue_strength}")
    ledger.append(
        event_id="episode-rain",
        event_type=EpisodeEventType.PERCEPTION,
        source=EvidenceSource.SELF_PERCEPTION,
        payload={"features": list(MEMORY_CUES), "context": "kitchen"},
    )
    memory = MemoryAccessibility(ledger, decay_rate=0.05, rehearsal_gain=0.2)
    memory.encode(
        "episode-rain", cue_signature=MEMORY_CUES,
        tick=0, encoding_strength=0.9,
    )
    before = memory.accessibility("episode-rain", tick=tick)
    candidates = memory.retrieve(
        QUERY_CUES, tick=tick, cue_strength=condition.cue_strength,
        limit=5, minimum_score=0.0,
    )
    candidate = next((item for item in candidates if item.event_id == "episode-rain"), None)
    activated = candidate is not None
    score = candidate.retrieval_score if candidate is not None else 0.0
    success = bool(activated and score >= condition.threshold)
    if success:
        memory.recall(
            "episode-rain", tick=tick, cue_signature=QUERY_CUES,
            cue_strength=condition.cue_strength,
        )
    trace = memory.traces[0]
    return {
        "cue_strength": condition.cue_strength,
        "threshold": condition.threshold,
        "candidate_activated": activated,
        "cue_similarity": round(candidate.cue_similarity, 6) if candidate else 0.0,
        "accessibility_before": round(before, 6),
        "activation_score": round(score, 6),
        "successful_recall": success,
        "retrieval_count_after": trace.retrieval_count,
        "accessibility_after": round(memory.accessibility("episode-rain", tick=tick), 6),
        "retrieval_events": sum(
            event.event_type is EpisodeEventType.MEMORY_RETRIEVAL
            for event in ledger.events
        ),
        "original_episode_unchanged": ledger.get("episode-rain").payload["features"] == list(MEMORY_CUES),
        "ledger_event_count": len(ledger.events),
    }


def run_experiment() -> dict:
    strengths = (0.0, 0.25, 0.5, 0.75, 1.0)
    threshold = 0.25
    rows = [
        run_trial(Condition(strength, threshold))
        for strength in strengths
    ]
    activated = all(row["candidate_activated"] for row in rows)
    successful_strengths = [
        row["cue_strength"] for row in rows if row["successful_recall"]
    ]
    return {
        "experiment": "NCA prototype 96 activation-to-recall gate",
        "protocol": (
            "Same episode, cue set, encoding, decay, evaluation tick and success threshold; "
            "only cue_strength changes. Each condition uses a fresh independent ledger."
        ),
        "parameters": {
            "query_cues": list(QUERY_CUES),
            "memory_cues": list(MEMORY_CUES),
            "evaluation_tick": 30,
            "encoding_strength": 0.9,
            "decay_rate": 0.05,
            "rehearsal_gain": 0.2,
            "success_threshold": threshold,
        },
        "conditions": [asdict(Condition(value, threshold)) for value in strengths],
        "rows": rows,
        "all_conditions_activate_candidate": activated,
        "successful_recall_strengths": successful_strengths,
        "interpretation": (
            "Candidate activation and successful recall are separate stages in this prototype. "
            "All conditions can surface the same candidate, while the explicit score threshold "
            "controls whether a MEMORY_RETRIEVAL event is recorded and rehearsal occurs. "
            "The threshold is an experimental parameter, not a measured biological constant."
        ),
        "limitations": (
            "The activation score reuses the current Jaccard/accessibility heuristic. "
            "The gate is an externally defined prototype policy, not yet part of the production "
            "MemoryAccessibility API. Failed attempts are reported by the experiment output, "
            "not appended to the durable episode ledger."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
