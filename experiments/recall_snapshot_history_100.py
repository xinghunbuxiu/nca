"""Prototype 100: immutable recall snapshots across later experience.

A recall report is a time-bounded observation of what was retrieved then.
Later episodes may change future retrieval, but must not rewrite the old report.
This prototype persists each report as an append-only MEMORY_RETRIEVAL event.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility
from nca.recall_report import RecallReport, form_recall_report


@dataclass(frozen=True)
class RecallSnapshot:
    event_id: str
    recall_tick: int
    cue_signature: tuple[str, ...]
    candidate_event_ids: tuple[str, ...]
    recalled_signal_ids: tuple[str, ...]
    evidence_source_event_ids: tuple[str, ...]


def _report_payload(report: RecallReport, cue_signature: tuple[str, ...]) -> dict[str, Any]:
    return {
        "recall_tick": report.recall_tick,
        "cue_signature": list(cue_signature),
        "candidate_event_ids": list(report.candidate_event_ids),
        "candidate_scores": [[event_id, score] for event_id, score in report.candidate_scores],
        "recalled_signal_ids": list(report.recalled_signal_ids),
        "evidence": [
            {
                "signal_id": row.signal_id,
                "support_score": row.support_score,
                "source_event_ids": list(row.source_event_ids),
                "source_bindings": [
                    {
                        "event_id": binding.event_id,
                        "context_signal_ids": list(binding.context_signal_ids),
                    }
                    for binding in row.source_bindings
                ],
            }
            for row in report.evidence
        ],
        "candidate_contexts": [
            {
                "event_id": row.event_id,
                "context_signal_ids": list(row.context_signal_ids),
            }
            for row in report.candidate_contexts
        ],
    }


def persist_recall_snapshot(
    ledger: EpisodeLedger,
    report: RecallReport,
    cue_signature: tuple[str, ...],
    *,
    event_id: str,
) -> RecallSnapshot:
    """Append an immutable retrieval snapshot with explicit evidence lineage."""
    if not isinstance(ledger, EpisodeLedger):
        raise TypeError("ledger must be an EpisodeLedger")
    if not isinstance(report, RecallReport):
        raise TypeError("report must be a RecallReport")
    if (not isinstance(cue_signature, tuple) or not cue_signature
            or len(cue_signature) != len(set(cue_signature))):
        raise ValueError("cue_signature must be a non-empty tuple of unique cues")
    if any(not isinstance(item, str) or not item.strip() for item in cue_signature):
        raise ValueError("cue_signature must contain non-empty strings")

    payload = _report_payload(report, cue_signature)
    source_ids = sorted({
        event_id
        for evidence in report.evidence
        for event_id in evidence.source_event_ids
    })
    # Candidate events and evidence sources must already exist. The ledger
    # validates parent references; this check also covers report evidence.
    for source_id in source_ids:
        ledger.get(source_id)
    ledger.append(
        event_id=event_id,
        event_type=EpisodeEventType.MEMORY_RETRIEVAL,
        source=EvidenceSource.SYSTEM_ACTION,
        payload={
            **payload,
            "snapshot_schema": 1,
            "evidence_origin_event_ids": source_ids,
        },
        parent_event_ids=tuple(report.candidate_event_ids),
    )
    return RecallSnapshot(
        event_id=event_id,
        recall_tick=report.recall_tick,
        cue_signature=cue_signature,
        candidate_event_ids=report.candidate_event_ids,
        recalled_signal_ids=report.recalled_signal_ids,
        evidence_source_event_ids=tuple(source_ids),
    )


def validate_recall_snapshot(
    ledger: EpisodeLedger,
    report: RecallReport,
    snapshot: RecallSnapshot,
) -> bool:
    """Check the stored snapshot against its immutable report and ledger roots."""
    event = ledger.get(snapshot.event_id)
    if event.event_type is not EpisodeEventType.MEMORY_RETRIEVAL:
        raise ValueError("snapshot reference is not a MEMORY_RETRIEVAL event")
    payload = event.payload
    if snapshot.recall_tick != report.recall_tick:
        raise ValueError("snapshot recall tick does not match report")
    if snapshot.candidate_event_ids != report.candidate_event_ids:
        raise ValueError("snapshot candidates do not match report")
    if snapshot.recalled_signal_ids != report.recalled_signal_ids:
        raise ValueError("snapshot recalled signals do not match report")
    expected = _report_payload(report, snapshot.cue_signature)
    for key, value in expected.items():
        if payload.get(key) != value:
            raise ValueError(f"stored recall snapshot differs from report: {key}")
    if payload.get("snapshot_schema") != 1:
        raise ValueError("unsupported recall snapshot schema")
    if tuple(event.parent_event_ids) != snapshot.candidate_event_ids:
        raise ValueError("snapshot candidate parents do not match")
    expected_sources = tuple(sorted({
        event_id
        for evidence in report.evidence
        for event_id in evidence.source_event_ids
    }))
    if expected_sources != snapshot.evidence_source_event_ids:
        raise ValueError("snapshot evidence source set does not match report")
    if tuple(sorted(payload.get("evidence_origin_event_ids", ()))) != expected_sources:
        raise ValueError("stored direct evidence event IDs do not match report")
    expected_origins = set()
    for source_id in expected_sources:
        for origin_id in ledger.evidence_origin_ids(source_id):
            expected_origins.add(origin_id)
    actual_origins = set(ledger.evidence_origin_ids(snapshot.event_id))
    if actual_origins != expected_origins:
        raise ValueError("snapshot evidence-origin closure does not match report")
    return True


def _build_scenario():
    """Create a single-episode recall report for focused snapshot tests."""
    ledger = EpisodeLedger(origin_namespace="nca-prototype-100-fixture")
    memory = MemoryAccessibility(ledger, decay_rate=0.0)
    cue = ("object:cup",)
    ledger.append(
        event_id="episode-early-blue-cup",
        event_type=EpisodeEventType.PERCEPTION,
        source=EvidenceSource.SELF_PERCEPTION,
        payload={
            "attended_signal_ids": ["object:cup", "detail:blue", "place:kitchen"],
            "context_signal_ids": ["place:kitchen"],
        },
    )
    memory.encode(
        "episode-early-blue-cup",
        cue_signature=("object:cup", "detail:blue", "place:kitchen"),
        tick=0,
        encoding_strength=0.6,
    )
    report = form_recall_report(
        memory, cue, tick=4, candidate_limit=1,
        minimum_candidate_score=0.0, minimum_item_score=0.0,
    )
    return ledger, report, cue


def run_experiment() -> dict[str, Any]:
    ledger = EpisodeLedger(origin_namespace="nca-prototype-100")
    memory = MemoryAccessibility(ledger, decay_rate=0.0)
    cue = ("object:cup",)

    ledger.append(
        event_id="episode-early-blue-cup",
        event_type=EpisodeEventType.PERCEPTION,
        source=EvidenceSource.SELF_PERCEPTION,
        payload={
            "attended_signal_ids": ["object:cup", "detail:blue", "place:kitchen"],
            "context_signal_ids": ["place:kitchen"],
        },
    )
    memory.encode(
        "episode-early-blue-cup",
        cue_signature=("object:cup", "detail:blue", "place:kitchen"),
        tick=0,
        encoding_strength=0.6,
    )
    first_report = form_recall_report(
        memory, cue, tick=4, candidate_limit=1,
        minimum_candidate_score=0.0, minimum_item_score=0.0,
    )
    first_snapshot = persist_recall_snapshot(
        ledger, first_report, cue, event_id="recall-snapshot-early",
    )
    first_payload_before = ledger.get(first_snapshot.event_id).payload

    # A later, more strongly encoded episode changes future candidate choice.
    ledger.append(
        event_id="episode-later-red-cup",
        event_type=EpisodeEventType.PERCEPTION,
        source=EvidenceSource.SELF_PERCEPTION,
        payload={
            "attended_signal_ids": ["object:cup", "detail:red", "place:office"],
            "context_signal_ids": ["place:office"],
        },
    )
    memory.encode(
        "episode-later-red-cup",
        cue_signature=("object:cup", "detail:red", "place:office"),
        tick=0,
        encoding_strength=0.95,
    )
    second_report = form_recall_report(
        memory, cue, tick=8, candidate_limit=1,
        minimum_candidate_score=0.0, minimum_item_score=0.0,
    )
    second_snapshot = persist_recall_snapshot(
        ledger, second_report, cue, event_id="recall-snapshot-later",
    )

    first_payload_after = ledger.get(first_snapshot.event_id).payload
    return {
        "experiment": "NCA prototype 100 immutable recall snapshots under later experience",
        "first_report_candidates": list(first_report.candidate_event_ids),
        "second_report_candidates": list(second_report.candidate_event_ids),
        "first_recalled_signals": list(first_report.recalled_signal_ids),
        "second_recalled_signals": list(second_report.recalled_signal_ids),
        "first_snapshot_unchanged": first_payload_before == first_payload_after,
        "first_snapshot_valid": validate_recall_snapshot(ledger, first_report, first_snapshot),
        "second_snapshot_valid": validate_recall_snapshot(ledger, second_report, second_snapshot),
        "ledger_event_count": len(ledger.events),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2))
