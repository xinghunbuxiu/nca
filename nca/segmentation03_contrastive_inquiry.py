"""Evidence-grounded contrastive inquiry protocol for SEGMENTATION-03.

A contrastive inquiry compares explicit, locally registered segmentation
hypotheses. It never invents spans, and responses are appended as occurrence
feedback through the existing hash-chained revision journal.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Mapping, Sequence

from nca.segmentation03_feedback import OccurrenceFeedback
from nca.segmentation03_hypotheses import CandidateHypothesisStore
from nca.segmentation03_revision import CandidateRevisionJournal


_SPECIAL = {"NONE_OF_THE_ABOVE", "UNSURE"}


def _digest(value: dict) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class ContrastiveSpan:
    candidate_id: str
    start: int
    end: int
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class SegmentationAlternative:
    alternative_id: str
    spans: tuple[ContrastiveSpan, ...]


@dataclass(frozen=True)
class ContrastiveInquiry:
    inquiry_id: str
    observation_id: str
    region_start: int
    region_end: int
    question: str
    alternatives: tuple[SegmentationAlternative, ...]
    uncertainty_reason: str


@dataclass(frozen=True)
class ContrastiveResponse:
    response_id: str
    inquiry_id: str
    selected_alternative_id: str
    source_id: str
    sequence: int
    reason: str = ""


class ContrastiveInquiryProtocol:
    """Commit contrastive questions, then append exact-occurrence responses."""

    def __init__(self, store: CandidateHypothesisStore):
        if not isinstance(store, CandidateHypothesisStore):
            raise ValueError("store must be CandidateHypothesisStore")
        self._journal = CandidateRevisionJournal(store)
        self._inquiries: list[dict] = []
        self._inquiry_ids: set[str] = set()
        self._responses: list[dict] = []
        self._response_ids: set[str] = set()

    def commit(self, inquiry: ContrastiveInquiry) -> dict:
        if not isinstance(inquiry, ContrastiveInquiry):
            raise ValueError("inquiry must be ContrastiveInquiry")
        if not inquiry.inquiry_id or inquiry.inquiry_id in self._inquiry_ids:
            raise ValueError("inquiry_id must be non-empty and unique")
        if not inquiry.question.strip() or not inquiry.uncertainty_reason.strip():
            raise ValueError("question and uncertainty_reason must be non-empty")
        store = self._journal.store()
        text = store.observation_text(inquiry.observation_id)
        if (type(inquiry.region_start) is not int
                or type(inquiry.region_end) is not int
                or inquiry.region_start < 0
                or inquiry.region_end <= inquiry.region_start
                or inquiry.region_end > len(text)):
            raise ValueError("inquiry region must be a valid in-range span")
        if (not isinstance(inquiry.alternatives, tuple)
                or len(inquiry.alternatives) < 2
                or any(not isinstance(x, SegmentationAlternative) for x in inquiry.alternatives)):
            raise ValueError("at least two typed explicit alternatives are required")

        alternative_ids = [x.alternative_id for x in inquiry.alternatives]
        if (any(not isinstance(x, str) or not x.strip() for x in alternative_ids)
                or len(set(alternative_ids)) != len(alternative_ids)
                or _SPECIAL.intersection(alternative_ids)):
            raise ValueError("alternative IDs must be unique non-reserved strings")

        registered = {
            (row.candidate_id, row.start, row.end): row
            for row in store.occurrences()
            if row.observation_id == inquiry.observation_id
            and row.start < inquiry.region_end
            and inquiry.region_start < row.end
        }
        referenced = set()
        normalized_alternatives = []
        for alternative in inquiry.alternatives:
            if (not isinstance(alternative.spans, tuple) or not alternative.spans
                    or any(not isinstance(x, ContrastiveSpan) for x in alternative.spans)):
                raise ValueError("each segmentation alternative must contain typed spans")
            spans = sorted(alternative.spans, key=lambda x: (x.start, x.end, x.candidate_id))
            cursor = inquiry.region_start
            normalized_spans = []
            for span in spans:
                if not isinstance(span, ContrastiveSpan):
                    raise ValueError("alternative spans must be ContrastiveSpan records")
                key = (span.candidate_id, span.start, span.end)
                row = registered.get(key)
                if row is None:
                    raise ValueError("alternative contains an unregistered or out-of-region span")
                if span.start != cursor:
                    raise ValueError("each alternative must tile the region without gaps or overlap")
                if (not isinstance(span.evidence_ids, tuple) or not span.evidence_ids
                        or any(not isinstance(x, str) or not x.strip() for x in span.evidence_ids)
                        or len(set(span.evidence_ids)) != len(span.evidence_ids)):
                    raise ValueError("each proposed span requires unique evidence IDs")
                available = set(row.discovery_evidence_ids)
                available.update(store.occurrence_status(
                    row.candidate_id, inquiry.observation_id, row.start, row.end
                )["evidence_event_ids"])
                if not set(span.evidence_ids).issubset(available):
                    raise ValueError("alternative references evidence outside its exact occurrence")
                cursor = span.end
                referenced.add(key)
                normalized_spans.append({
                    "candidate_id": span.candidate_id,
                    "start": span.start,
                    "end": span.end,
                    "evidence_ids": list(span.evidence_ids),
                })
            if cursor != inquiry.region_end:
                raise ValueError("each alternative must cover the complete inquiry region")
            normalized_alternatives.append({
                "alternative_id": alternative.alternative_id,
                "spans": normalized_spans,
            })

        # Every registered candidate occurrence in the region must participate
        # in at least one alternative; otherwise the contrast omits live evidence.
        if referenced != set(registered):
            raise ValueError("alternatives do not account for every registered candidate occurrence")

        body = {
            "inquiry_id": inquiry.inquiry_id,
            "observation_id": inquiry.observation_id,
            "region_start": inquiry.region_start,
            "region_end": inquiry.region_end,
            "question": inquiry.question,
            "alternatives": normalized_alternatives,
            "uncertainty_reason": inquiry.uncertainty_reason,
            "sequence": len(self._inquiries) + 1,
        }
        record = {**body, "inquiry_digest": _digest(body)}
        self._inquiries.append(record)
        self._inquiry_ids.add(inquiry.inquiry_id)
        return dict(record)

    def respond(self, response: ContrastiveResponse) -> dict:
        if not isinstance(response, ContrastiveResponse):
            raise ValueError("response must be ContrastiveResponse")
        if not response.response_id or response.response_id in self._response_ids:
            raise ValueError("response_id must be non-empty and unique")
        inquiry = next((x for x in self._inquiries
                        if x["inquiry_id"] == response.inquiry_id), None)
        if inquiry is None:
            raise ValueError("response requires a previously committed inquiry")
        if (not isinstance(response.selected_alternative_id, str)
                or not response.selected_alternative_id):
            raise ValueError("selected_alternative_id must be a non-empty string")
        if not response.source_id:
            raise ValueError("response source_id must be non-empty")
        if (type(response.sequence) is not int
                or response.sequence != len(self._responses) + 1):
            raise ValueError("response sequence must be the next contiguous integer")

        alternative_ids = {x["alternative_id"] for x in inquiry["alternatives"]}
        if response.selected_alternative_id not in alternative_ids | _SPECIAL:
            raise ValueError("response must select a listed alternative, NONE_OF_THE_ABOVE, or UNSURE")

        selected = next((x for x in inquiry["alternatives"]
                         if x["alternative_id"] == response.selected_alternative_id), None)
        selected_keys = set()
        if selected is not None:
            selected_keys = {
                (x["candidate_id"], x["start"], x["end"])
                for x in selected["spans"]
            }

        store = self._journal.store()
        rows = [
            x for x in store.occurrences()
            if x.observation_id == inquiry["observation_id"]
            and x.start < inquiry["region_end"]
            and inquiry["region_start"] < x.end
        ]
        # Validate the entire batch before the first append.
        next_event_sequence = len(store.snapshot()["feedback"]["events"]) + 1
        planned = []
        for index, row in enumerate(sorted(rows, key=lambda x: (
                x.start, x.end, x.candidate_id))):
            if response.selected_alternative_id == "UNSURE":
                judgment = "UNSURE"
            elif (row.candidate_id, row.start, row.end) in selected_keys:
                judgment = "UNIT_HERE"
            else:
                judgment = "NOT_UNIT_HERE"
            planned.append((row, OccurrenceFeedback(
                event_id=f"{response.response_id}:{index + 1}",
                sequence=next_event_sequence + index,
                observation_id=row.observation_id,
                start=row.start,
                end=row.end,
                judgment=judgment,
                source_id=response.source_id,
                reason=response.reason or response.selected_alternative_id,
            )))

        revisions = []
        for row, event in planned:
            revisions.append(self._journal.append_feedback(row.candidate_id, event))

        body = {
            **asdict(response),
            "inquiry_digest": inquiry["inquiry_digest"],
            "feedback_events": [asdict(event) for _, event in planned],
            "revision_ids": [x["revision_id"] for x in revisions],
            "revision_digests": [x["revision_digest"] for x in revisions],
            "sequence": response.sequence,
        }
        record = {**body, "response_digest": _digest(body)}
        self._responses.append(record)
        self._response_ids.add(response.response_id)
        return dict(record)

    def inquiries(self) -> tuple[dict, ...]:
        return tuple(dict(x) for x in self._inquiries)

    def responses(self) -> tuple[dict, ...]:
        return tuple(dict(x) for x in self._responses)

    def journal(self) -> CandidateRevisionJournal:
        return self._journal

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "journal": self._journal.snapshot(),
            "inquiries": [dict(x) for x in self._inquiries],
            "responses": [dict(x) for x in self._responses],
        }

    @classmethod
    def restore(cls, observations: Mapping[str, str], snapshot: dict) -> "ContrastiveInquiryProtocol":
        if (not isinstance(snapshot, dict)
                or set(snapshot) != {"schema_version", "journal", "inquiries", "responses"}
                or type(snapshot["schema_version"]) is not int
                or snapshot["schema_version"] != 1
                or not isinstance(snapshot["inquiries"], list)
                or not isinstance(snapshot["responses"], list)):
            raise ValueError("invalid contrastive snapshot schema")
        journal = CandidateRevisionJournal.restore(observations, snapshot["journal"])
        protocol = cls.__new__(cls)
        protocol._journal = journal
        protocol._inquiries = []
        protocol._inquiry_ids = set()
        protocol._responses = []
        protocol._response_ids = set()

        for raw in snapshot["inquiries"]:
            if not isinstance(raw, dict) or raw.get("sequence") != len(protocol._inquiries) + 1:
                raise ValueError("invalid contrastive inquiry sequence")
            body = {k: v for k, v in raw.items() if k != "inquiry_digest"}
            if raw.get("inquiry_digest") != _digest(body):
                raise ValueError("contrastive inquiry digest mismatch")
            if raw.get("inquiry_id") in protocol._inquiry_ids:
                raise ValueError("duplicate contrastive inquiry ID")
            protocol._inquiries.append(dict(raw))
            protocol._inquiry_ids.add(raw["inquiry_id"])

        all_revisions = journal.revisions()
        bound_revision_ids = []
        for raw in snapshot["responses"]:
            if not isinstance(raw, dict) or raw.get("sequence") != len(protocol._responses) + 1:
                raise ValueError("invalid contrastive response sequence")
            body = {k: v for k, v in raw.items() if k != "response_digest"}
            if raw.get("response_digest") != _digest(body):
                raise ValueError("contrastive response digest mismatch")
            inquiry = next((x for x in protocol._inquiries
                            if x["inquiry_id"] == raw.get("inquiry_id")), None)
            if inquiry is None or inquiry["inquiry_digest"] != raw.get("inquiry_digest"):
                raise ValueError("contrastive response inquiry binding mismatch")
            revision_ids = raw.get("revision_ids")
            revision_digests = raw.get("revision_digests")
            if (not isinstance(revision_ids, list)
                    or not isinstance(revision_digests, list)
                    or len(revision_ids) != len(raw.get("feedback_events", []))
                    or len(revision_digests) != len(revision_ids)):
                raise ValueError("contrastive response revision binding is invalid")
            for rid, digest, event in zip(revision_ids, revision_digests, raw["feedback_events"]):
                revision = next((x for x in all_revisions if x["revision_id"] == rid), None)
                if revision is None or revision["revision_digest"] != digest or revision["feedback"] != event:
                    raise ValueError("contrastive response revision replay mismatch")
                bound_revision_ids.append(rid)
            if raw.get("response_id") in protocol._response_ids:
                raise ValueError("duplicate contrastive response ID")
            protocol._responses.append(dict(raw))
            protocol._response_ids.add(raw["response_id"])

        if set(bound_revision_ids) != {x["revision_id"] for x in all_revisions}:
            raise ValueError("unbound contrastive revisions exist")
        return protocol
