"""Controlled comparison of cue match and memory age in episodic retrieval."""
from __future__ import annotations

import json

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility


CURRENT_CUES = ("rain", "roof", "indoor")


def build_memory(*, reverse_match: bool = False):
    ledger = EpisodeLedger(origin_namespace="nca-prototype-95")
    if reverse_match:
        episodes = (
            ("old-weak", ("rain", "kitchen"), 0, {"context": "kitchen"}),
            ("new-strong", ("rain", "roof", "indoor", "office"), 40, {"context": "office"}),
        )
    else:
        episodes = (
            ("old-strong", ("rain", "roof", "indoor", "kitchen"), 0, {"context": "kitchen"}),
            ("new-weak", ("rain", "office"), 40, {"context": "office"}),
        )
    memory = MemoryAccessibility(ledger, decay_rate=0.04, rehearsal_gain=0.0)
    for event_id, cues, tick, context in episodes:
        ledger.append(
            event_id=event_id,
            event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"auditory_features": list(cues), **context},
        )
        memory.encode(event_id, cue_signature=cues, tick=tick, encoding_strength=0.9)
    return ledger, memory


def _metrics(memory: MemoryAccessibility, *, cue_strength: float) -> dict:
    candidates = memory.retrieve(CURRENT_CUES, tick=50, cue_strength=cue_strength, limit=2)
    return {
        item.event_id: {
            "cue_similarity": round(item.cue_similarity, 6),
            "accessibility": round(item.accessibility, 6),
            "retrieval_score": round(item.retrieval_score, 6),
        }
        for item in candidates
    }


def run_experiment() -> dict:
    _, memory = build_memory()
    strengths = (0.0, 0.1, 0.2, 0.5, 1.0)
    rankings = {}
    for strength in strengths:
        candidates = memory.retrieve(CURRENT_CUES, tick=50, cue_strength=strength, limit=2)
        rankings[str(strength)] = [item.event_id for item in candidates]
    primary_metrics = _metrics(memory, cue_strength=0.2)
    reverse_ledger, reverse_memory = build_memory(reverse_match=True)
    reverse_candidates = reverse_memory.retrieve(
        CURRENT_CUES, tick=50, cue_strength=0.0, limit=2
    )
    return {
        "experiment": "NCA prototype 95 cue match versus recency",
        "current_cues": list(CURRENT_CUES),
        "evaluation_tick": 50,
        "encoding": {
            "old_tick": 0,
            "new_tick": 40,
            "encoding_strength": 0.9,
            "decay_rate": 0.04,
            "rehearsal_gain": 0.0,
        },
        "primary_condition": {
            "candidate_metrics": primary_metrics,
            "rankings_by_cue_strength": rankings,
        },
        "reverse_condition": {
            "ranking_accessibility_only": [x.event_id for x in reverse_candidates],
            "candidate_metrics": {
                x.event_id: {
                    "cue_similarity": round(x.cue_similarity, 6),
                    "accessibility": round(x.accessibility, 6),
                    "retrieval_score": round(x.retrieval_score, 6),
                }
                for x in reverse_candidates
            },
            "ledger_event_count": len(reverse_ledger.events),
        },
        "interpretation": (
            "The existing score combines cue Jaccard similarity and accessibility. "
            "A newer weakly matching episode can beat an older strongly matching one "
            "when cue_strength is low; increasing cue_strength lets match quality dominate. "
            "When recency and match quality both favor the same episode, the effects align. "
            "This is a controlled property of the current scoring formula, not a claim "
            "that human recall uses this exact equation."
        ),
        "boundary": (
            "Cue similarity is structural Jaccard overlap, not semantic understanding. "
            "The cue_strength parameter is an experimental weighting parameter, not a "
            "physiological constant or a calibrated measure of attention."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
