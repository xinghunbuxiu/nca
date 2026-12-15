"""Prototype 99: validate recall-content provenance against the ledger.

Prototype 98 separated content kinds, but its record validator only checked
field shape. This audit binds each record back to the actual RecallReport and
EpisodeLedger so fabricated or stale lineage cannot pass as valid provenance.
"""
from __future__ import annotations

from dataclasses import dataclass

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.recall_report import RecallReport

from experiments.recall_content_origin_98 import (
    ContentOriginKind,
    RecallContentRecord,
    _signal_sources,
    _validate_record,
)


@dataclass(frozen=True)
class LineageAudit:
    valid: bool
    expected_source_event_ids: tuple[str, ...]
    actual_source_event_ids: tuple[str, ...]


def _build_context():
    from experiments.recall_content_origin_98 import AttributionStatus, _build_scenario, run_experiment
    ledger, _, report = _build_scenario()
    # Recreate the typed records from the canonical prototype output.
    records = []
    for row in run_experiment()["records"]:
        records.append(RecallContentRecord(
            content_id=row["content_id"],
            content=row["content"],
            origin_kind=ContentOriginKind(row["origin_kind"]),
            source_event_ids=tuple(row["source_event_ids"]),
            supporting_signal_ids=tuple(row["supporting_signal_ids"]),
            inference_parent_signal_ids=tuple(row["inference_parent_signal_ids"]),
            expectation_event_id=row["expectation_event_id"],
            attributed_source_event_ids=tuple(row["attributed_source_event_ids"]),
            attribution_status=AttributionStatus(row["attribution_status"]),
        ))
    inferred = next(row for row in records if row.origin_kind is ContentOriginKind.INFERRED)
    ledger.append(
        event_id="inference-blue-cup-in-kitchen",
        event_type=EpisodeEventType.INFERENCE,
        source=EvidenceSource.INTERNAL_INFERENCE,
        payload={
            "claim": inferred.content,
            "premise_signal_ids": list(inferred.inference_parent_signal_ids),
            "inference_rule": "SAME_EPISODE_PREMISE_INTERSECTION",
            "evidence_origin_event_ids": list(inferred.source_event_ids),
        },
        parent_event_ids=tuple(
            event_id for event_id in inferred.source_event_ids
            if not event_id.startswith(ledger.origin_namespace + ":")
        ),
    )
    return ledger, report, tuple(records)


def _validated_signal_sources(ledger: EpisodeLedger, report: RecallReport, signal_id: str) -> tuple[str, ...]:
    """Require report source bindings to describe the same cues in the ledger."""
    source_ids = _signal_sources(report, signal_id)
    if not source_ids:
        raise ValueError("recall report signal has no source events")
    for event_id in source_ids:
        try:
            event = ledger.get(event_id)
        except KeyError as exc:
            raise ValueError(f"report source event is absent from ledger: {event_id}") from exc
        attended = event.payload.get("attended_signal_ids", [])
        if signal_id not in attended:
            raise ValueError("report signal is not present in its ledger source event")
    return source_ids


def validate_record_lineage(
    record: RecallContentRecord,
    ledger: EpisodeLedger,
    report: RecallReport,
) -> LineageAudit:
    """Validate record lineage against canonical report and ledger evidence."""
    _validate_record(record)
    candidate_ids = set(report.candidate_event_ids)
    for candidate_id in report.candidate_event_ids:
        try:
            ledger.get(candidate_id)
        except KeyError as exc:
            raise ValueError(f"recall candidate is absent from ledger: {candidate_id}") from exc
    if record.origin_kind is ContentOriginKind.RECOLLECTED:
        for attributed_id in record.attributed_source_event_ids:
            if attributed_id not in candidate_ids:
                raise ValueError("attributed source is not a candidate in the recall report")
            try:
                ledger.get(attributed_id)
            except KeyError as exc:
                raise ValueError(f"attributed source is absent from ledger: {attributed_id}") from exc
        if not record.supporting_signal_ids:
            raise ValueError("recalled record requires supporting signals")
        expected = set(_validated_signal_sources(ledger, report, record.supporting_signal_ids[0]))
        for signal_id in record.supporting_signal_ids[1:]:
            expected.intersection_update(_validated_signal_sources(ledger, report, signal_id))
        if not expected:
            raise ValueError("recalled signals do not share an episode source")
        if tuple(sorted(expected)) != tuple(sorted(record.source_event_ids)):
            raise ValueError("recalled source lineage does not match report evidence")
        if record.content not in record.supporting_signal_ids:
            raise ValueError("recalled content does not match its supporting signal")

    elif record.origin_kind is ContentOriginKind.INFERRED:
        expected = set(_validated_signal_sources(ledger, report, record.inference_parent_signal_ids[0]))
        for signal_id in record.inference_parent_signal_ids[1:]:
            expected.intersection_update(_validated_signal_sources(ledger, report, signal_id))
        if not expected:
            raise ValueError("inference premises do not share an episode source")
        if tuple(sorted(expected)) != tuple(sorted(record.source_event_ids)):
            raise ValueError("inferred lineage is not the premise-source intersection")
        matching = [
            event for event in ledger.events
            if event.event_type is EpisodeEventType.INFERENCE
            and event.payload.get("claim") == record.content
        ]
        if len(matching) != 1:
            raise ValueError("inferred content must match exactly one ledger inference event")
        inference = matching[0]
        if tuple(inference.payload.get("premise_signal_ids", ())) != record.inference_parent_signal_ids:
            raise ValueError("inference event premises do not match recall record")
        expected_origins = None
        for signal_id in record.inference_parent_signal_ids:
            signal_origins = set()
            for source_event_id in _validated_signal_sources(ledger, report, signal_id):
                signal_origins.update(ledger.evidence_origin_ids(source_event_id))
            expected_origins = signal_origins if expected_origins is None else expected_origins.intersection(signal_origins)
        if tuple(sorted(ledger.evidence_origin_ids(inference.event_id))) != tuple(sorted(expected_origins or ())):
            raise ValueError("inference event evidence lineage does not match premise sources")

    elif record.origin_kind is ContentOriginKind.EXPECTED:
        try:
            expectation = ledger.get(record.expectation_event_id or "")
        except KeyError as exc:
            raise ValueError("expectation event does not exist in ledger") from exc
        if expectation.event_type is not EpisodeEventType.TEMPORAL_EXPECTATION:
            raise ValueError("expectation reference is not a temporal expectation event")
        if expectation.payload.get("expected_signal_id") != record.content:
            raise ValueError("expected content does not match expectation event")
        expected = set(ledger.evidence_origin_ids(expectation.event_id))
        if not expected:
            raise ValueError("expectation has no historical evidence basis")
        if tuple(sorted(expected)) != tuple(sorted(record.source_event_ids)):
            raise ValueError("expected lineage does not match expectation evidence")

    else:
        raise ValueError("unsupported content origin kind")

    for event_id in record.source_event_ids:
        # Evidence-origin IDs are namespace-qualified; RecallReport source IDs
        # are ledger-local. Resolve both forms without conflating their domains.
        prefix = f"{ledger.origin_namespace}:"
        local_event_id = event_id[len(prefix):] if event_id.startswith(prefix) else event_id
        try:
            ledger.get(local_event_id)
        except KeyError as exc:
            raise ValueError(f"source event does not exist: {event_id}") from exc

    return LineageAudit(
        valid=True,
        expected_source_event_ids=tuple(sorted(expected)),
        actual_source_event_ids=tuple(sorted(record.source_event_ids)),
    )
