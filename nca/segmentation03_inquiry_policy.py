"""Deterministic maximum-overlap inquiry-selection baseline.

This policy selects where to ask, not what the answer is. It sees only the
candidate hypothesis store and its public occurrence-scoped evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Sequence, Mapping
from nca.segmentation03_hypotheses import CandidateHypothesisStore
from nca.segmentation03_interaction import Inquiry


@dataclass(frozen=True)
class InquirySelection:
    status: str
    inquiry: Inquiry | None
    reason: str
    competing_hypothesis_count: int


_DECISIVE = {"SUPPORTED_HERE", "REJECTED_HERE"}


def select_maximum_overlap_inquiry(
    store: CandidateHypothesisStore, inquiry_id: str,
    prior_inquiries: Sequence[Mapping] = (),
) -> InquirySelection:
    if not isinstance(store, CandidateHypothesisStore):
        raise ValueError("store must be CandidateHypothesisStore")
    if not isinstance(inquiry_id, str) or not inquiry_id.strip():
        raise ValueError("inquiry_id must be non-empty")

    if isinstance(prior_inquiries, (str, bytes)) or not isinstance(prior_inquiries, Sequence):
        raise ValueError("prior_inquiries must be a sequence of inquiry records")
    asked_occurrences = set()
    for record in prior_inquiries:
        if not isinstance(record, Mapping):
            raise ValueError("prior inquiry records must be mappings")
        required = {"candidate_id", "observation_id", "start", "end"}
        if not required.issubset(record):
            raise ValueError("prior inquiry record is missing occurrence binding")
        key = (record["candidate_id"], record["observation_id"],
               record["start"], record["end"])
        if (not isinstance(key[0], str) or not isinstance(key[1], str)
                or type(key[2]) is not int or type(key[3]) is not int):
            raise ValueError("prior inquiry occurrence binding is invalid")
        asked_occurrences.add(key)

    occurrences = store.occurrences()
    if not occurrences:
        return InquirySelection("ABSTAIN", None, "NO_CANDIDATE_OCCURRENCES", 0)

    ranked = []
    for row in occurrences:
        status = store.occurrence_status(
            row.candidate_id, row.observation_id, row.start, row.end
        )
        if status["status"] in _DECISIVE:
            continue
        occurrence_key = (
            row.candidate_id, row.observation_id, row.start, row.end
        )
        if occurrence_key in asked_occurrences:
            continue
        overlapping = [
            other for other in occurrences
            if other.observation_id == row.observation_id
            and other.start < row.end and row.start < other.end
        ]
        # A useful first question requires at least one competing hypothesis.
        if len(overlapping) < 2:
            continue
        evidence_ids = tuple(
            status["discovery_evidence_ids"] + status["evidence_event_ids"]
        )
        if not evidence_ids:
            continue
        # Sort key makes tie-breaking independent of insertion order.
        ranked.append((
            -len(overlapping), row.observation_id, row.start, row.end,
            row.candidate_id, row, evidence_ids,
        ))

    if not ranked:
        unresolved = [
            row for row in occurrences
            if store.occurrence_status(
                row.candidate_id, row.observation_id, row.start, row.end
            )["status"] not in _DECISIVE
        ]
        if not unresolved:
            reason = "ALL_CANDIDATE_OCCURRENCES_HAVE_DECISIVE_EVIDENCE"
        elif all((
            row.candidate_id, row.observation_id, row.start, row.end
        ) in asked_occurrences for row in unresolved):
            reason = "ALL_UNRESOLVED_OCCURRENCES_ALREADY_ASKED"
        elif not any(
            other.observation_id == row.observation_id
            and other.start < row.end and row.start < other.end
            and other != row
            for row in unresolved for other in occurrences
        ):
            reason = "NO_COMPETING_OVERLAP_HYPOTHESES"
        else:
            reason = "NO_LOCAL_EVIDENCE_TO_GROUND_INQUIRY"
        return InquirySelection("ABSTAIN", None, reason, 0)

    ranked.sort(key=lambda item: item[:5])
    count = -ranked[0][0]
    row = ranked[0][5]
    evidence_ids = ranked[0][6]
    inquiry = Inquiry(
        inquiry_id=inquiry_id,
        candidate_id=row.candidate_id,
        observation_id=row.observation_id,
        start=row.start,
        end=row.end,
        question_kind="UNIT_BOUNDARY",
        question="Should this exact span be one reusable expression in this occurrence?",
        alternatives=("UNIT_HERE", "NOT_UNIT_HERE", "UNSURE"),
        uncertainty_reason="overlapping candidate hypotheses remain unresolved",
        evidence_ids=evidence_ids,
    )
    return InquirySelection("ASK", inquiry, "MAXIMUM_OVERLAP_UNRESOLVED_REGION", count)
