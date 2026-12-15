"""Prototype 98: distinguish recalled, inferred, and expected content.

Source attribution is a separate axis: an item can be genuinely recalled from
one episode while its contextual source is incorrectly attributed to another.
This experiment reuses the existing recall report and source-attribution APIs.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from enum import Enum

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility
from nca.recall_report import form_recall_report
from nca.source_attribution import (
    SourceAttributionStatus,
    infer_source_attribution,
)


class ContentOriginKind(str, Enum):
    RECOLLECTED = "RECOLLECTED"
    INFERRED = "INFERRED"
    EXPECTED = "EXPECTED"


class AttributionStatus(str, Enum):
    MATCHED = "MATCHED"
    MISATTRIBUTED = "MISATTRIBUTED"
    AMBIGUOUS = "AMBIGUOUS"
    UNRESOLVED = "UNRESOLVED"
    INHERITED_FROM_PREMISES = "INHERITED_FROM_PREMISES"
    NOT_APPLICABLE = "NOT_APPLICABLE"


@dataclass(frozen=True)
class RecallContentRecord:
    content_id: str
    content: str
    origin_kind: ContentOriginKind
    source_event_ids: tuple[str, ...]
    supporting_signal_ids: tuple[str, ...] = ()
    inference_parent_signal_ids: tuple[str, ...] = ()
    expectation_event_id: str | None = None
    attributed_source_event_ids: tuple[str, ...] = ()
    attribution_status: AttributionStatus = AttributionStatus.NOT_APPLICABLE


def _validate_record(record: RecallContentRecord) -> None:
    if not isinstance(record, RecallContentRecord):
        raise TypeError("record must be RecallContentRecord")
    for name, values in (
        ("source_event_ids", record.source_event_ids),
        ("supporting_signal_ids", record.supporting_signal_ids),
        ("inference_parent_signal_ids", record.inference_parent_signal_ids),
        ("attributed_source_event_ids", record.attributed_source_event_ids),
    ):
        if (not isinstance(values, tuple)
                or any(not isinstance(value, str) or not value.strip() for value in values)
                or len(values) != len(set(values))):
            raise ValueError(f"{name} must contain unique non-empty strings")

    if record.origin_kind is ContentOriginKind.RECOLLECTED:
        if not record.source_event_ids or not record.supporting_signal_ids:
            raise ValueError("recalled content requires actual source events and recalled signals")
        if record.inference_parent_signal_ids or record.expectation_event_id is not None:
            raise ValueError("recalled content cannot carry inference or expectation provenance")
        if record.attribution_status not in (
            AttributionStatus.MATCHED, AttributionStatus.MISATTRIBUTED,
            AttributionStatus.AMBIGUOUS, AttributionStatus.UNRESOLVED,
        ):
            raise ValueError("recalled content requires an attribution result")
    elif record.origin_kind is ContentOriginKind.INFERRED:
        if not record.source_event_ids or len(record.inference_parent_signal_ids) < 2:
            raise ValueError("inferred content requires source lineage and at least two premises")
        if record.supporting_signal_ids or record.expectation_event_id is not None:
            raise ValueError("inferred content is not a directly recalled item or expectation")
        if record.attribution_status is not AttributionStatus.INHERITED_FROM_PREMISES:
            raise ValueError("inferred content must identify inherited premise lineage")
        if record.attributed_source_event_ids:
            raise ValueError("inferred content cannot claim an independently attributed source")
    elif record.origin_kind is ContentOriginKind.EXPECTED:
        if not record.expectation_event_id or not record.source_event_ids:
            raise ValueError("expected content requires an expectation event and its basis")
        if (record.supporting_signal_ids or record.inference_parent_signal_ids
                or record.attributed_source_event_ids):
            raise ValueError("expectation must remain separate from current recalled content")
        if record.attribution_status is not AttributionStatus.NOT_APPLICABLE:
            raise ValueError("source attribution does not apply to an expectation")
    else:
        raise ValueError("unknown content origin kind")


def _signal_sources(report, signal_id: str) -> tuple[str, ...]:
    item = next((row for row in report.evidence if row.signal_id == signal_id), None)
    if item is None:
        raise ValueError(f"required recalled signal is absent: {signal_id}")
    return item.source_event_ids


def _build_scenario():
    ledger = EpisodeLedger(origin_namespace="nca-prototype-98")

    # Separate historical observations support an expectation. They are not
    # encoded into the current recall memory and cannot become current recall.
    for event_id in ("prior-cup-kitchen-1", "prior-cup-kitchen-2"):
        ledger.append(
            event_id=event_id,
            event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"features": ["object:cup", "place:kitchen"]},
        )
    expectation_event = ledger.append(
        event_id="expectation-cup-context",
        event_type=EpisodeEventType.TEMPORAL_EXPECTATION,
        source=EvidenceSource.INTERNAL_INFERENCE,
        payload={
            "expected_signal_id": "place:kitchen",
            "evidence_origin_event_ids": ["prior-cup-kitchen-1", "prior-cup-kitchen-2"],
            "confidence": 1.0,
        },
        parent_event_ids=("prior-cup-kitchen-1", "prior-cup-kitchen-2"),
    )

    episodes = (
        ("current-episode-kitchen", (
            "object:cup", "detail:blue", "place:kitchen", "time:morning",
        ), ("place:kitchen", "time:morning")),
        ("current-episode-office", (
            "object:cup", "detail:red", "place:office", "time:evening",
        ), ("place:office", "time:evening")),
    )
    memory = MemoryAccessibility(ledger, decay_rate=0.0)
    for event_id, signals, context in episodes:
        ledger.append(
            event_id=event_id,
            event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={
                "attended_signal_ids": list(signals),
                "context_signal_ids": list(context),
            },
        )
        memory.encode(
            event_id, cue_signature=signals, tick=0, encoding_strength=0.9,
        )

    report = form_recall_report(
        memory, ("object:cup",), tick=10, candidate_limit=2,
        minimum_candidate_score=0.0, minimum_item_score=0.0, cue_strength=0.8,
    )
    return ledger, expectation_event, report


def run_experiment() -> dict:
    ledger, expectation_event, report = _build_scenario()
    attribution = infer_source_attribution(
        report,
        {
            "detail:blue": ("place:kitchen",),
            "detail:red": ("place:kitchen",),  # Deliberately misleading context.
            "object:cup": ("place:kitchen", "place:office"),
        },
        minimum_context_similarity=0.1,
        ambiguity_margin=0.05,
    )
    attribution_by_signal = {row.signal_id: row for row in attribution}
    records: list[RecallContentRecord] = []

    for signal_id in ("detail:blue", "detail:red", "object:cup", "place:kitchen"):
        evidence = next(row for row in report.evidence if row.signal_id == signal_id)
        inferred_source = attribution_by_signal[signal_id]
        if inferred_source.status is SourceAttributionStatus.AMBIGUOUS:
            status = AttributionStatus.AMBIGUOUS
        elif inferred_source.status is SourceAttributionStatus.UNRESOLVED:
            status = AttributionStatus.UNRESOLVED
        elif set(inferred_source.attributed_source_event_ids) == set(evidence.source_event_ids):
            status = AttributionStatus.MATCHED
        else:
            status = AttributionStatus.MISATTRIBUTED
        records.append(RecallContentRecord(
            content_id=f"recalled:{signal_id}",
            content=signal_id,
            origin_kind=ContentOriginKind.RECOLLECTED,
            source_event_ids=evidence.source_event_ids,
            supporting_signal_ids=(signal_id,),
            attributed_source_event_ids=inferred_source.attributed_source_event_ids,
            attribution_status=status,
        ))

    # Derive a structured relation from three directly recalled premises.
    # The source is the intersection of their actual source bindings, not the
    # source guessed by contextual attribution.
    inference_parents = ("object:cup", "detail:blue", "place:kitchen")
    inferred_sources = set(_signal_sources(report, inference_parents[0]))
    for signal_id in inference_parents[1:]:
        inferred_sources.intersection_update(_signal_sources(report, signal_id))
    if not inferred_sources:
        raise ValueError("inference premises do not share a source episode")
    inference_event = ledger.append(
        event_id="inference-blue-cup-in-kitchen",
        event_type=EpisodeEventType.INFERENCE,
        source=EvidenceSource.INTERNAL_INFERENCE,
        payload={
            "claim": "cup:blue_in_kitchen",
            "premise_signal_ids": list(inference_parents),
            "inference_rule": "SAME_EPISODE_PREMISE_INTERSECTION",
            "evidence_origin_event_ids": sorted(inferred_sources),
        },
        parent_event_ids=tuple(sorted(inferred_sources)),
    )
    records.append(RecallContentRecord(
        content_id="inferred:cup-blue-in-kitchen",
        content="cup:blue_in_kitchen",
        origin_kind=ContentOriginKind.INFERRED,
        source_event_ids=tuple(sorted(inferred_sources)),
        inference_parent_signal_ids=inference_parents,
        attribution_status=AttributionStatus.INHERITED_FROM_PREMISES,
    ))

    # An expectation with the same value as one current recalled cue remains
    # a separate record, supported by older events, not by the current episode.
    expectation_sources = ledger.evidence_origin_ids(expectation_event.event_id)
    records.append(RecallContentRecord(
        content_id="expected:place-kitchen",
        content="place:kitchen",
        origin_kind=ContentOriginKind.EXPECTED,
        source_event_ids=expectation_sources,
        expectation_event_id=expectation_event.event_id,
        attribution_status=AttributionStatus.NOT_APPLICABLE,
    ))

    for record in records:
        _validate_record(record)

    red = next(row for row in records if row.content_id == "recalled:detail:red")
    blue = next(row for row in records if row.content_id == "recalled:detail:blue")
    shared = next(row for row in records if row.content_id == "recalled:object:cup")
    inferred = next(row for row in records if row.origin_kind is ContentOriginKind.INFERRED)
    expected = next(row for row in records if row.origin_kind is ContentOriginKind.EXPECTED)
    same_value_kinds = [
        row.origin_kind.value for row in records if row.content == "place:kitchen"
    ]

    return {
        "experiment": "NCA prototype 98 recalled versus inferred versus expected content",
        "protocol": (
            "Retrieve two current episodes. Preserve actual source bindings. Add one "
            "same-episode inference, one expectation supported only by earlier episodes, "
            "and one deliberately misleading context-based source attribution."
        ),
        "current_candidate_event_ids": list(report.candidate_event_ids),
        "records": [
            {
                **asdict(row),
                "origin_kind": row.origin_kind.value,
                "attribution_status": row.attribution_status.value,
            }
            for row in records
        ],
        "checks": {
            "red_detail_actual_source": list(red.source_event_ids),
            "red_detail_context_attribution": list(red.attributed_source_event_ids),
            "red_detail_flagged_misattributed": red.attribution_status is AttributionStatus.MISATTRIBUTED,
            "blue_detail_source_matched": blue.attribution_status is AttributionStatus.MATCHED,
            "shared_object_source_ambiguous": shared.attribution_status is AttributionStatus.AMBIGUOUS,
            "inference_source_lineage": list(inferred.source_event_ids),
            "inference_parent_signals": list(inferred.inference_parent_signal_ids),
            "expectation_event_id": expected.expectation_event_id,
            "expectation_basis_origins": list(expected.source_event_ids),
            "same_content_has_separate_recalled_and_expected_records": (
                sorted(same_value_kinds) == ["EXPECTED", "RECOLLECTED"]
            ),
            "inference_event_id": inference_event.event_id,
            "inference_event_evidence_origins": list(ledger.evidence_origin_ids(inference_event.event_id)),
            "expectation_is_not_current_recall": not set(expected.source_event_ids).intersection(
                report.candidate_event_ids
            ),
        },
        "interpretation": (
            "Content origin and source attribution are independent dimensions. A recalled "
            "item can be misattributed; an inference inherits premise lineage but is not a "
            "directly recalled item; an expectation can share a value with a recalled item "
            "without becoming current episodic evidence."
        ),
        "limitations": (
            "Signals and the inference rule are manually specified. This tests provenance "
            "separation, not human false-memory rates, semantic understanding, or a neural "
            "reconstruction process. No production memory API is changed."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
