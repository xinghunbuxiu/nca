"""Append-only, replayable revision journal for SEGMENTATION-03 hypotheses.

The journal records how occurrence-scoped feedback changes a candidate occurrence's
evidence status. It does not infer linguistic truth or generalize feedback globally.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from typing import Mapping

from nca.segmentation03_feedback import OccurrenceFeedback
from nca.segmentation03_hypotheses import CandidateHypothesisStore


def _canonical_digest(value: dict) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class CandidateRevisionJournal:
    """Hash-chained feedback revisions over an append-only hypothesis store."""

    def __init__(self, store: CandidateHypothesisStore):
        if not isinstance(store, CandidateHypothesisStore):
            raise ValueError("store must be CandidateHypothesisStore")
        if store.snapshot()["feedback"]["events"]:
            raise ValueError("journal must start from a store without prior feedback")
        self._store = store
        self._revisions: list[dict] = []

    def append_feedback(self, candidate_id: str, event: OccurrenceFeedback) -> dict:
        if not isinstance(candidate_id, str) or not candidate_id:
            raise ValueError("candidate_id must be non-empty")
        before = self._store.occurrence_status(
            candidate_id, event.observation_id, event.start, event.end
        )["status"]
        after = self._store.append_feedback(event)["status"]
        store_digest = _canonical_digest(self._store.snapshot())
        body = {
            "revision_id": f"revision-{len(self._revisions) + 1:06d}",
            "sequence": len(self._revisions) + 1,
            "candidate_id": candidate_id,
            "feedback": asdict(event),
            "before_status": before,
            "after_status": after,
            "previous_revision_digest": (
                self._revisions[-1]["revision_digest"] if self._revisions else None
            ),
            "store_digest": store_digest,
        }
        revision = {**body, "revision_digest": _canonical_digest(body)}
        self._revisions.append(revision)
        return dict(revision)

    def revisions(self) -> tuple[dict, ...]:
        return tuple(dict(row) for row in self._revisions)

    def store(self) -> CandidateHypothesisStore:
        return self._store

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "store": self._store.snapshot(),
            "revisions": [dict(row) for row in self._revisions],
        }

    @classmethod
    def restore(cls, observations: Mapping[str, str], snapshot: dict) -> "CandidateRevisionJournal":
        if (not isinstance(snapshot, dict)
                or set(snapshot) != {"schema_version", "store", "revisions"}
                or type(snapshot["schema_version"]) is not int
                or snapshot["schema_version"] != 1
                or not isinstance(snapshot["revisions"], list)):
            raise ValueError("invalid revision journal snapshot schema")
        final_store_snapshot = snapshot["store"]
        if not isinstance(final_store_snapshot, dict):
            raise ValueError("invalid revision store snapshot")
        base_snapshot = {
            "schema_version": final_store_snapshot.get("schema_version"),
            "candidate_occurrences": final_store_snapshot.get("candidate_occurrences"),
            "feedback": {"schema_version": 1, "events": []},
        }
        store = CandidateHypothesisStore.restore(observations, base_snapshot)
        journal = cls(store)
        for raw in snapshot["revisions"]:
            if not isinstance(raw, dict) or set(raw) != {
                "revision_id", "sequence", "candidate_id", "feedback",
                "before_status", "after_status", "previous_revision_digest",
                "store_digest", "revision_digest",
            }:
                raise ValueError("invalid revision record schema")
            feedback_raw = raw["feedback"]
            if not isinstance(feedback_raw, dict):
                raise ValueError("invalid revision feedback record")
            event = OccurrenceFeedback(**feedback_raw)
            replayed = journal.append_feedback(raw["candidate_id"], event)
            if replayed != raw:
                raise ValueError("revision hash chain or replay state mismatch")
        if journal._store.snapshot() != final_store_snapshot:
            raise ValueError("revision replay does not match stored hypothesis state")
        return journal
