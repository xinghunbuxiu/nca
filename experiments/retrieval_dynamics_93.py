"""Controlled comparison of unrehearsed, once-retrieved and repeatedly retrieved memory."""
from __future__ import annotations

import json
from dataclasses import dataclass, asdict

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility


@dataclass(frozen=True)
class RetrievalCondition:
    name: str
    retrieval_ticks: tuple[int, ...]


def run_trial(condition: RetrievalCondition, *, evaluation_tick: int = 50) -> dict:
    ledger = EpisodeLedger(origin_namespace=f"nca-93-{condition.name}")
    ledger.append(
        event_id="episode-original",
        event_type=EpisodeEventType.PERCEPTION,
        source=EvidenceSource.SELF_PERCEPTION,
        payload={"features": ["rain", "roof-sound"], "context": ["indoors"]},
    )
    memory = MemoryAccessibility(ledger, decay_rate=0.05, rehearsal_gain=0.2)
    memory.encode("episode-original", cue_signature=("rain", "roof-sound"),
                  tick=0, encoding_strength=0.9)
    initial = memory.accessibility("episode-original", tick=0)
    before_retrieval_access = []
    for tick in condition.retrieval_ticks:
        before_retrieval_access.append(memory.accessibility("episode-original", tick=tick))
        memory.recall("episode-original", tick=tick, cue_signature=("rain",))
    trace = memory.traces[0]
    return {
        "condition": condition.name,
        "retrieval_ticks": list(condition.retrieval_ticks),
        "retrieval_count": trace.retrieval_count,
        "accessibility_before_each_retrieval": [round(x, 6) for x in before_retrieval_access],
        "accessibility_at_evaluation": round(
            memory.accessibility("episode-original", tick=evaluation_tick), 6
        ),
        "evaluation_tick": evaluation_tick,
        "encoded_content_unchanged": trace.cue_signature == ("rain", "roof-sound"),
        "encoding_tick_unchanged": trace.encoding_tick == 0,
        "encoding_strength_unchanged": trace.encoding_strength == 0.9,
        "original_episode_content": ledger.get("episode-original").payload,
        "retrieval_event_count": sum(
            event.event_type is EpisodeEventType.MEMORY_RETRIEVAL
            for event in ledger.events
        ),
        "retrieval_parent_ids": [
            list(event.parent_event_ids) for event in ledger.events
            if event.event_type is EpisodeEventType.MEMORY_RETRIEVAL
        ],
        "trace_count": len(memory.traces),
        "initial_accessibility": initial,
    }


def run_experiment() -> dict:
    conditions = (
        RetrievalCondition("no_retrieval", ()),
        RetrievalCondition("one_retrieval", (40,)),
        RetrievalCondition("three_retrievals", (20, 30, 40)),
    )
    rows = [run_trial(condition) for condition in conditions]
    accesses = [row["accessibility_at_evaluation"] for row in rows]
    return {
        "experiment": "NCA prototype 93 retrieval-induced accessibility",
        "protocol": "same encoded episode, same evaluation tick, one factor changed: retrieval count",
        "parameters": {
            "decay_rate": 0.05,
            "rehearsal_gain": 0.2,
            "encoding_strength": 0.9,
            "evaluation_tick": 50,
        },
        "conditions": [asdict(condition) for condition in conditions],
        "rows": rows,
        "monotonic_accessibility_by_retrieval_count": accesses == sorted(accesses),
        "interpretation": (
            "In this implementation, explicit recall events increase later accessibility. "
            "This is a model behavior under controlled parameters, not a biological law. "
            "Candidate search alone is not rehearsal, and increased accessibility does not "
            "mean the stored episode content or source changed."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
