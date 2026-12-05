"""Occurrence-level decisions over overlapping SEGMENTATION-03 hypotheses.

This layer summarizes only explicit evidence attached to candidate occurrences
overlapping a queried source span. It never promotes a judgment to other contexts.
"""
from __future__ import annotations

from nca.segmentation03_hypotheses import CandidateHypothesisStore


_UNRESOLVED = {"UNREVIEWED", "UNKNOWN"}


class OccurrenceDecisionEngine:
    def __init__(self, store: CandidateHypothesisStore):
        if not isinstance(store, CandidateHypothesisStore):
            raise ValueError("store must be CandidateHypothesisStore")
        self._store = store

    def decide_region(self, observation_id: str, start: int, end: int) -> dict:
        """Summarize every candidate span that overlaps [start, end)."""
        observations = self._store._observations
        if observation_id not in observations:
            raise ValueError("unknown observation_id")
        text = observations[observation_id]
        if (type(start) is not int or type(end) is not int or start < 0
                or end <= start or end > len(text)):
            raise ValueError("query region must be a valid in-range integer pair")

        rows = []
        for occurrence in self._store.occurrences():
            if occurrence.observation_id != observation_id:
                continue
            if occurrence.start < end and start < occurrence.end:
                status = self._store.occurrence_status(
                    occurrence.candidate_id, observation_id,
                    occurrence.start, occurrence.end,
                )["status"]
                rows.append({
                    "candidate_id": occurrence.candidate_id,
                    "surface": occurrence.surface,
                    "start": occurrence.start,
                    "end": occurrence.end,
                    "status": status,
                    "exact_region_match": (
                        occurrence.start == start and occurrence.end == end
                    ),
                    "discovery_evidence_ids": list(
                        occurrence.discovery_evidence_ids
                    ),
                })
        rows.sort(key=lambda row: (
            row["start"], row["end"], row["candidate_id"]
        ))

        supported = [x for x in rows if x["status"] == "SUPPORTED_HERE"]
        rejected = [x for x in rows if x["status"] == "REJECTED_HERE"]
        conflicted = [x for x in rows if x["status"] == "CONFLICT"]
        unresolved = [x for x in rows if x["status"] in _UNRESOLVED]

        if not rows:
            decision = "UNKNOWN"
            reason = "NO_OVERLAPPING_CANDIDATE_EVIDENCE"
        elif conflicted:
            decision = "CONFLICT"
            reason = "AT_LEAST_ONE_OVERLAPPING_OCCURRENCE_HAS_CONFLICTING_FEEDBACK"
        elif len(supported) > 1:
            decision = "MULTIPLE_SUPPORTED"
            reason = "MORE_THAN_ONE_OVERLAPPING_HYPOTHESIS_HAS_LOCAL_SUPPORT"
        elif len(supported) == 1 and unresolved:
            decision = "SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES"
            reason = "ONE_LOCAL_HYPOTHESIS_SUPPORTED_BUT_ALTERNATIVES_REMAIN_UNRESOLVED"
        elif len(supported) == 1:
            decision = "SUPPORTED_LOCAL"
            reason = "ONE_LOCAL_HYPOTHESIS_SUPPORTED_AND_ALL_OVERLAPPING_ALTERNATIVES_REJECTED"
        elif unresolved:
            decision = "UNKNOWN"
            reason = "NO_SUPPORTED_HYPOTHESIS_AND_AT_LEAST_ONE_UNRESOLVED_ALTERNATIVE"
        else:
            decision = "NO_SUPPORTED_CANDIDATE"
            reason = "ALL_OVERLAPPING_CANDIDATE_OCCURRENCES_REJECTED"

        return {
            "observation_id": observation_id,
            "query_start": start,
            "query_end": end,
            "query_surface": text[start:end],
            "decision": decision,
            "reason": reason,
            "candidate_count": len(rows),
            "supported_count": len(supported),
            "rejected_count": len(rejected),
            "conflict_count": len(conflicted),
            "unresolved_count": len(unresolved),
            "candidates": rows,
            "scope": "THIS_OBSERVATION_AND_OVERLAPPING_SPANS_ONLY",
            "global_surface_promotion": False,
        }
