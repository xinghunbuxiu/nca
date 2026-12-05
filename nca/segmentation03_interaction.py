"""Occurrence-scoped inquiry/teacher-response protocol for SEGMENTATION-03.

An inquiry is committed before a response can be accepted. Responses become
ordinary append-only occurrence feedback and hash-chained revisions; they are
never promoted to a global lexical rule.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Mapping

from nca.segmentation03_feedback import OccurrenceFeedback
from nca.segmentation03_hypotheses import CandidateHypothesisStore
from nca.segmentation03_revision import CandidateRevisionJournal

_ALLOWED = {"UNIT_HERE", "NOT_UNIT_HERE", "UNSURE"}
_ALTERNATIVES = ("UNIT_HERE", "NOT_UNIT_HERE", "UNSURE")


def _digest(value: dict) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class Inquiry:
    inquiry_id: str
    candidate_id: str
    observation_id: str
    start: int
    end: int
    question_kind: str
    question: str
    alternatives: tuple[str, ...]
    uncertainty_reason: str
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class TeacherResponse:
    response_id: str
    inquiry_id: str
    judgment: str
    source_id: str
    sequence: int
    reason: str = ""


class Segmentation03Interaction:
    """Coordinates inquiry commitment and evidence ingestion."""

    def __init__(self, store: CandidateHypothesisStore):
        if not isinstance(store, CandidateHypothesisStore):
            raise ValueError("store must be CandidateHypothesisStore")
        self._journal = CandidateRevisionJournal(store)
        self._inquiries: list[dict] = []
        self._inquiry_ids: set[str] = set()
        self._responses: list[dict] = []
        self._response_ids: set[str] = set()

    def commit_inquiry(self, inquiry: Inquiry) -> dict:
        if not isinstance(inquiry, Inquiry):
            raise ValueError("inquiry must be Inquiry")
        if not inquiry.inquiry_id or inquiry.inquiry_id in self._inquiry_ids:
            raise ValueError("inquiry_id must be non-empty and unique")
        if not inquiry.candidate_id or not inquiry.question_kind:
            raise ValueError("candidate_id and question_kind must be non-empty")
        if not inquiry.question.strip() or not inquiry.uncertainty_reason.strip():
            raise ValueError("question and uncertainty_reason must be non-empty")
        if tuple(inquiry.alternatives) != _ALTERNATIVES:
            raise ValueError("alternatives must use the exact public response vocabulary")
        if not inquiry.evidence_ids or len(set(inquiry.evidence_ids)) != len(inquiry.evidence_ids):
            raise ValueError("evidence_ids must be non-empty and unique")
        occurrence = self._journal.store().occurrence_status(
            inquiry.candidate_id, inquiry.observation_id, inquiry.start, inquiry.end
        )
        available = set(occurrence["discovery_evidence_ids"])
        available.update(occurrence["evidence_event_ids"])
        if not set(inquiry.evidence_ids).issubset(available):
            raise ValueError("evidence_ids must exist on the exact candidate occurrence")
        body = {
            **asdict(inquiry),
            "alternatives": list(inquiry.alternatives),
            "evidence_ids": list(inquiry.evidence_ids),
            "sequence": len(self._inquiries) + 1,
        }
        record = {**body, "inquiry_digest": _digest(body)}
        self._inquiries.append(record)
        self._inquiry_ids.add(inquiry.inquiry_id)
        return dict(record)

    def submit_teacher_response(self, response: TeacherResponse) -> dict:
        if not isinstance(response, TeacherResponse):
            raise ValueError("response must be TeacherResponse")
        if not response.response_id or response.response_id in self._response_ids:
            raise ValueError("response_id must be non-empty and unique")
        inquiry = next((row for row in self._inquiries
                        if row["inquiry_id"] == response.inquiry_id), None)
        if inquiry is None:
            raise ValueError("response requires a previously committed inquiry")
        if response.judgment not in _ALLOWED:
            raise ValueError("unsupported teacher judgment")
        if not response.source_id:
            raise ValueError("response source_id must be non-empty")
        if type(response.sequence) is not int or response.sequence != len(self._responses) + 1:
            raise ValueError("response sequence must be the next contiguous integer")
        event_sequence = len(self._journal.store().snapshot()["feedback"]["events"]) + 1
        event = OccurrenceFeedback(
            event_id=response.response_id,
            sequence=event_sequence,
            observation_id=inquiry["observation_id"],
            start=inquiry["start"],
            end=inquiry["end"],
            judgment=response.judgment,
            source_id=response.source_id,
            reason=response.reason,
        )
        revision = self._journal.append_feedback(inquiry["candidate_id"], event)
        body = {
            **asdict(response),
            "inquiry_digest": inquiry["inquiry_digest"],
            "feedback_event": asdict(event),
            "revision_id": revision["revision_id"],
            "revision_digest": revision["revision_digest"],
            "sequence": response.sequence,
        }
        record = {**body, "response_digest": _digest(body)}
        self._responses.append(record)
        self._response_ids.add(response.response_id)
        return dict(record)

    def inquiries(self) -> tuple[dict, ...]:
        return tuple(dict(row) for row in self._inquiries)

    def responses(self) -> tuple[dict, ...]:
        return tuple(dict(row) for row in self._responses)

    def journal(self) -> CandidateRevisionJournal:
        return self._journal

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "journal": self._journal.snapshot(),
            "inquiries": [dict(row) for row in self._inquiries],
            "responses": [dict(row) for row in self._responses],
        }

    @classmethod
    def restore(cls, observations: Mapping[str, str], snapshot: dict) -> "Segmentation03Interaction":
        if (not isinstance(snapshot, dict)
                or set(snapshot) != {"schema_version", "journal", "inquiries", "responses"}
                or type(snapshot["schema_version"]) is not int
                or snapshot["schema_version"] != 1
                or not isinstance(snapshot["inquiries"], list)
                or not isinstance(snapshot["responses"], list)):
            raise ValueError("invalid interaction snapshot schema")
        journal = CandidateRevisionJournal.restore(observations, snapshot["journal"])
        interaction = cls.__new__(cls)
        interaction._journal = journal
        interaction._inquiries = []
        interaction._inquiry_ids = set()
        interaction._responses = []
        interaction._response_ids = set()
        for raw in snapshot["inquiries"]:
            if not isinstance(raw, dict) or set(raw) != {
                "inquiry_id", "candidate_id", "observation_id", "start", "end",
                "question_kind", "question", "alternatives", "uncertainty_reason",
                "evidence_ids", "sequence", "inquiry_digest",
            }:
                raise ValueError("invalid inquiry record schema")
            body = {k: raw[k] for k in raw if k not in {"sequence", "inquiry_digest"}}
            body["alternatives"] = list(raw["alternatives"])
            body["evidence_ids"] = list(raw["evidence_ids"])
            expected = {**body, "sequence": len(interaction._inquiries) + 1}
            if raw["sequence"] != expected["sequence"] or raw["inquiry_digest"] != _digest(expected):
                raise ValueError("inquiry sequence or digest mismatch")
            inquiry = Inquiry(
                raw["inquiry_id"], raw["candidate_id"], raw["observation_id"],
                raw["start"], raw["end"], raw["question_kind"], raw["question"],
                tuple(raw["alternatives"]), raw["uncertainty_reason"],
                tuple(raw["evidence_ids"]),
            )
            # Revalidate against the restored candidate inventory and evidence.
            record = interaction._validate_restored_inquiry(inquiry, raw)
            interaction._inquiries.append(record)
            interaction._inquiry_ids.add(inquiry.inquiry_id)
        # Responses are validated by deterministic replay through the public API.
        for raw in snapshot["responses"]:
            if not isinstance(raw, dict) or set(raw) != {
                "response_id", "inquiry_id", "judgment", "source_id", "sequence",
                "reason", "inquiry_digest", "feedback_event", "revision_id",
                "revision_digest", "response_digest",
            }:
                raise ValueError("invalid teacher response record schema")
            body = {k: raw[k] for k in raw if k != "response_digest"}
            if raw["response_digest"] != _digest(body):
                raise ValueError("teacher response digest mismatch")
            inquiry = next((x for x in interaction._inquiries
                            if x["inquiry_id"] == raw["inquiry_id"]), None)
            if inquiry is None or raw["inquiry_digest"] != inquiry["inquiry_digest"]:
                raise ValueError("teacher response inquiry binding mismatch")
            event = raw["feedback_event"]
            if (event["observation_id"], event["start"], event["end"]) != (
                inquiry["observation_id"], inquiry["start"], inquiry["end"]
            ):
                raise ValueError("teacher response occurrence binding mismatch")
            # Journal already contains the corresponding event; verify its exact record.
            revisions = interaction._journal.revisions()
            revision = next((x for x in revisions if x["revision_id"] == raw["revision_id"]), None)
            if revision is None or revision["feedback"] != event or revision["revision_digest"] != raw["revision_digest"]:
                raise ValueError("teacher response revision binding mismatch")
            interaction._responses.append(dict(raw))
            interaction._response_ids.add(raw["response_id"])
        if len(interaction._responses) != len(interaction._journal.revisions()):
            raise ValueError("unbound revisions exist in interaction journal")
        return interaction

    def _validate_restored_inquiry(self, inquiry: Inquiry, raw: dict) -> dict:
        if inquiry.inquiry_id in self._inquiry_ids:
            raise ValueError("duplicate inquiry ID in snapshot")
        if tuple(inquiry.alternatives) != _ALTERNATIVES:
            raise ValueError("invalid inquiry alternatives")
        occurrence = self._journal.store().occurrence_status(
            inquiry.candidate_id, inquiry.observation_id, inquiry.start, inquiry.end
        )
        available = set(occurrence["discovery_evidence_ids"])
        available.update(occurrence["evidence_event_ids"])
        # Later responses may add evidence; discovery evidence must still be valid.
        if not set(inquiry.evidence_ids).issubset(
            available | {e["response_id"] for e in self._responses}
        ):
            raise ValueError("restored inquiry references unknown evidence")
        return dict(raw)
