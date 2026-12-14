"""Controlled test of recency-driven competition among episodic memories."""
from __future__ import annotations

import json

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility


CUES = ("rain", "roof-sound")


def build_memory(*, decay_rate: float = 0.04):
    ledger = EpisodeLedger(origin_namespace="nca-prototype-94")
    ledger.append(
        event_id="a-old",
        event_type=EpisodeEventType.PERCEPTION,
        source=EvidenceSource.SELF_PERCEPTION,
        payload={"auditory_features": ["rain", "roof-sound"], "context": ["kitchen"]},
    )
    ledger.append(
        event_id="z-new",
        event_type=EpisodeEventType.PERCEPTION,
        source=EvidenceSource.SELF_PERCEPTION,
        payload={"auditory_features": ["rain", "roof-sound"], "context": ["office"]},
    )
    memory = MemoryAccessibility(ledger, decay_rate=decay_rate, rehearsal_gain=0.0)
    memory.encode("a-old", cue_signature=CUES, tick=0, encoding_strength=0.9)
    memory.encode("z-new", cue_signature=CUES, tick=40, encoding_strength=0.9)
    return ledger, memory


def run_experiment() -> dict:
    ledger, memory = build_memory(decay_rate=0.04)
    tick = 50
    old_before = memory.accessibility("a-old", tick=tick)
    new_before = memory.accessibility("z-new", tick=tick)

    decay_candidates = memory.retrieve(CUES, tick=tick, cue_strength=0.0, limit=2)
    cue_dominant_candidates = memory.retrieve(CUES, tick=tick, cue_strength=1.0, limit=2)
    limited_candidates = memory.retrieve(CUES, tick=tick, cue_strength=0.0, limit=1)

    _, no_decay_memory = build_memory(decay_rate=0.0)
    no_decay_candidates = no_decay_memory.retrieve(CUES, tick=tick, cue_strength=0.0, limit=2)

    old_after = memory.accessibility("a-old", tick=tick)
    old_event = ledger.get("a-old")
    return {
        "experiment": "NCA prototype 94 recent-experience retrieval competition",
        "tick": tick,
        "parameters": {
            "decay_rate": 0.04,
            "rehearsal_gain": 0.0,
            "encoding_strength": 0.9,
            "old_encoding_tick": 0,
            "new_encoding_tick": 40,
            "cue_strength_accessibility_only": 0.0,
        },
        "conditions": {
            "decay_enabled": {
                "old_accessibility": round(old_before, 6),
                "new_accessibility": round(new_before, 6),
                "old_score": round(next(x.retrieval_score for x in decay_candidates if x.event_id == "a-old"), 6),
                "new_score": round(next(x.retrieval_score for x in decay_candidates if x.event_id == "z-new"), 6),
                "ranking": [x.event_id for x in decay_candidates],
            },
            "cue_dominant": {
                "old_score": round(next(x.retrieval_score for x in cue_dominant_candidates if x.event_id == "a-old"), 6),
                "new_score": round(next(x.retrieval_score for x in cue_dominant_candidates if x.event_id == "z-new"), 6),
                "ranking": [x.event_id for x in cue_dominant_candidates],
            },
            "no_decay": {
                "old_accessibility": round(next(x.accessibility for x in no_decay_candidates if x.event_id == "a-old"), 6),
                "new_accessibility": round(next(x.accessibility for x in no_decay_candidates if x.event_id == "z-new"), 6),
                "ranking": [x.event_id for x in no_decay_candidates],
            },
        },
        "candidate_counts": {
            "capacity_1": len(limited_candidates),
            "capacity_2": len(decay_candidates),
        },
        "old_episode_preserved": (
            old_event.payload == {
                "auditory_features": ["rain", "roof-sound"],
                "context": ["kitchen"],
            }
            and old_after == old_before
            and len(memory.traces) == 2
        ),
        "interpretation": (
            "A newer episode can rank ahead because its accessibility has decayed less. "
            "This is not destructive weakening or overwriting of the older trace. "
            "Candidate capacity can hide the older episode from the returned shortlist. "
            "With cue_strength=1, the score formula masks accessibility differences, but "
            "the existing sort tie-break still prefers higher accessibility. With zero "
            "decay, the age effect disappears. These are implementation behaviors, not "
            "claims about a universal biological recency law."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
