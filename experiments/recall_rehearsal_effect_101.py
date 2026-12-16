"""Prototype 101: repeated recall and changes in subsequent recall.

This isolates the existing rehearsal-count accessibility effect. It does not
claim that recalled content is rewritten or that rehearsal improves truth.
"""
from __future__ import annotations

from typing import Any

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility
from experiments.recall_snapshot_history_100 import (
    persist_recall_snapshot,
    validate_recall_snapshot,
)
from nca.recall_report import form_recall_report


def run_experiment() -> dict[str, Any]:
    ledger = EpisodeLedger(origin_namespace="nca-prototype-101")
    memory = MemoryAccessibility(ledger, decay_rate=0.05, rehearsal_gain=0.4)
    episode_id = "episode-single-green-cup"
    cue = ("object:cup",)

    ledger.append(
        event_id=episode_id,
        event_type=EpisodeEventType.PERCEPTION,
        source=EvidenceSource.SELF_PERCEPTION,
        payload={
            "attended_signal_ids": ["object:cup", "detail:green", "place:table"],
            "context_signal_ids": ["place:table"],
        },
    )
    memory.encode(
        episode_id,
        cue_signature=("object:cup", "detail:green", "place:table"),
        tick=0,
        encoding_strength=0.4,
    )

    first_report = form_recall_report(
        memory, cue, tick=4, candidate_limit=1,
        minimum_candidate_score=0.0, minimum_item_score=0.0, cue_strength=0.25,
    )
    first_snapshot = persist_recall_snapshot(
        ledger, first_report, cue, event_id="recall-snapshot-before-rehearsal",
    )
    first_payload = ledger.get(first_snapshot.event_id).payload
    first_accessibility = memory.accessibility(episode_id, tick=4)

    # A successful direct recall is an explicit retrieval event. It changes
    # retrieval_count, not the encoded episode payload or its source identity.
    memory.recall(episode_id, tick=4, cue_signature=cue)
    after_one_accessibility = memory.accessibility(episode_id, tick=4)
    second_report = form_recall_report(
        memory, cue, tick=4, candidate_limit=1,
        minimum_candidate_score=0.0, minimum_item_score=0.0, cue_strength=0.25,
    )
    second_snapshot = persist_recall_snapshot(
        ledger, second_report, cue, event_id="recall-snapshot-after-rehearsal",
    )

    # A second successful recall tests whether the same modeled effect repeats.
    memory.recall(episode_id, tick=4, cue_signature=cue)
    after_two_accessibility = memory.accessibility(episode_id, tick=4)
    third_report = form_recall_report(
        memory, cue, tick=4, candidate_limit=1,
        minimum_candidate_score=0.0, minimum_item_score=0.0, cue_strength=0.25,
    )
    third_snapshot = persist_recall_snapshot(
        ledger, third_report, cue, event_id="recall-snapshot-after-second-rehearsal",
    )

    return {
        "experiment": "NCA prototype 101 repeated recall and subsequent recall",
        "candidate_ids": [
            list(first_report.candidate_event_ids),
            list(second_report.candidate_event_ids),
            list(third_report.candidate_event_ids),
        ],
        "recalled_signals": [
            list(first_report.recalled_signal_ids),
            list(second_report.recalled_signal_ids),
            list(third_report.recalled_signal_ids),
        ],
        "retrieval_scores": [
            first_report.candidate_scores[0][1],
            second_report.candidate_scores[0][1],
            third_report.candidate_scores[0][1],
        ],
        "accessibility": [
            first_accessibility,
            after_one_accessibility,
            after_two_accessibility,
        ],
        "retrieval_count": memory.traces[0].retrieval_count,
        "original_episode_payload_unchanged": (
            ledger.get(episode_id).payload["attended_signal_ids"]
            == ["object:cup", "detail:green", "place:table"]
        ),
        "first_snapshot_unchanged": ledger.get(first_snapshot.event_id).payload == first_payload,
        "snapshots_valid": [
            validate_recall_snapshot(ledger, first_report, first_snapshot),
            validate_recall_snapshot(ledger, second_report, second_snapshot),
            validate_recall_snapshot(ledger, third_report, third_snapshot),
        ],
        "independent_source_count": len(ledger.evidence_origin_ids(episode_id)),
        "ledger_event_count": len(ledger.events),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2))
