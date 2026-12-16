"""Prototype 102: rehearsal bias under competition between similar episodes.

The experiment asks whether repeatedly retrieving one of two similar episodes
changes which episode wins a later shared-cue retrieval. It separates ranking
bias from signal provenance: a higher-ranked episode must not absorb details
belonging only to its competitor.
"""
from __future__ import annotations

from typing import Any

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility
from nca.recall_report import form_recall_report
from experiments.recall_snapshot_history_100 import (
    persist_recall_snapshot,
    validate_recall_snapshot,
)


def _add_episode(
    ledger: EpisodeLedger,
    memory: MemoryAccessibility,
    *,
    event_id: str,
    detail: str,
    place: str,
    strength: float,
) -> None:
    ledger.append(
        event_id=event_id,
        event_type=EpisodeEventType.PERCEPTION,
        source=EvidenceSource.SELF_PERCEPTION,
        payload={
            "attended_signal_ids": ["object:cup", detail, place],
            "context_signal_ids": [place],
        },
    )
    memory.encode(
        event_id,
        cue_signature=("object:cup", detail, place),
        tick=0,
        encoding_strength=strength,
    )


def _report(memory: MemoryAccessibility, ledger: EpisodeLedger, *, suffix: str):
    cue = ("object:cup",)
    report = form_recall_report(
        memory,
        cue,
        tick=4,
        candidate_limit=2,
        minimum_candidate_score=0.0,
        minimum_item_score=0.0,
        cue_strength=0.25,
    )
    snapshot = persist_recall_snapshot(
        ledger, report, cue, event_id=f"recall-snapshot-102-{suffix}",
    )
    return report, snapshot


def run_experiment() -> dict[str, Any]:
    ledger = EpisodeLedger(origin_namespace="nca-prototype-102")
    memory = MemoryAccessibility(ledger, decay_rate=0.05, rehearsal_gain=0.4)

    _add_episode(
        ledger, memory, event_id="episode-green-cup-kitchen",
        detail="detail:green", place="place:kitchen", strength=0.45,
    )
    _add_episode(
        ledger, memory, event_id="episode-red-cup-office",
        detail="detail:red", place="place:office", strength=0.65,
    )

    initial, initial_snapshot = _report(memory, ledger, suffix="initial")
    initial_snapshot_payload = ledger.get(initial_snapshot.event_id).payload

    # Rehearse only the lower-accessibility green-cup episode.
    memory.recall(
        "episode-green-cup-kitchen", tick=4, cue_signature=("object:cup",),
        cue_strength=0.25,
    )
    after_one, after_one_snapshot = _report(memory, ledger, suffix="after-one")
    memory.recall(
        "episode-green-cup-kitchen", tick=4, cue_signature=("object:cup",),
        cue_strength=0.25,
    )
    after_two, after_two_snapshot = _report(memory, ledger, suffix="after-two")

    def signal_sources(report):
        return {
            row.signal_id: list(row.source_event_ids)
            for row in report.evidence
        }

    return {
        "experiment": "NCA prototype 102 rehearsal bias under similar-episode competition",
        "candidate_order": [
            list(initial.candidate_event_ids),
            list(after_one.candidate_event_ids),
            list(after_two.candidate_event_ids),
        ],
        "candidate_scores": [
            [[event_id, score] for event_id, score in report.candidate_scores]
            for report in (initial, after_one, after_two)
        ],
        "accessibility": {
            "green_episode": memory.accessibility(
                "episode-green-cup-kitchen", tick=4
            ),
            "red_episode": memory.accessibility(
                "episode-red-cup-office", tick=4
            ),
        },
        "green_retrieval_count": next(
            trace.retrieval_count for trace in memory.traces
            if trace.event_id == "episode-green-cup-kitchen"
        ),
        "red_retrieval_count": next(
            trace.retrieval_count for trace in memory.traces
            if trace.event_id == "episode-red-cup-office"
        ),
        "signal_sources": {
            "initial": signal_sources(initial),
            "after_one": signal_sources(after_one),
            "after_two": signal_sources(after_two),
        },
        "green_episode_payload_unchanged": (
            ledger.get("episode-green-cup-kitchen").payload["attended_signal_ids"]
            == ["object:cup", "detail:green", "place:kitchen"]
        ),
        "red_episode_payload_unchanged": (
            ledger.get("episode-red-cup-office").payload["attended_signal_ids"]
            == ["object:cup", "detail:red", "place:office"]
        ),
        "initial_snapshot_unchanged": (
            ledger.get(initial_snapshot.event_id).payload == initial_snapshot_payload
        ),
        "snapshots_valid": [
            validate_recall_snapshot(ledger, report, snapshot)
            for report, snapshot in (
                (initial, initial_snapshot),
                (after_one, after_one_snapshot),
                (after_two, after_two_snapshot),
            )
        ],
        "independent_origin_counts": {
            "green": len(ledger.evidence_origin_ids("episode-green-cup-kitchen")),
            "red": len(ledger.evidence_origin_ids("episode-red-cup-office")),
        },
        "ledger_event_count": len(ledger.events),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2))
