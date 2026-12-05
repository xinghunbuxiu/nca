"""Source-aware evidence audit for SEGMENTATION-05.

This layer reports corroboration and disagreement without deciding linguistic truth.
Repeated answers from one source do not count as independent corroboration.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from nca.segmentation03_feedback import OccurrenceFeedback


def audit_occurrence_evidence(events: Iterable[OccurrenceFeedback],
                              observation_id: str, start: int, end: int) -> dict:
    if not isinstance(observation_id, str) or not observation_id:
        raise ValueError("observation_id must be non-empty")
    if type(start) is not int or type(end) is not int or start < 0 or end <= start:
        raise ValueError("invalid occurrence span")
    selected = []
    for event in events:
        if not isinstance(event, OccurrenceFeedback):
            raise ValueError("events must contain OccurrenceFeedback records")
        if (event.observation_id, event.start, event.end) == (observation_id, start, end):
            selected.append(event)
    if not selected:
        return {
            "observation_id": observation_id, "start": start, "end": end,
            "status": "UNREVIEWED", "event_count": 0, "source_count": 0,
            "support_sources": [], "rejection_sources": [], "unsure_sources": [],
            "independent_corroboration": False,
        }

    by_source = defaultdict(set)
    for event in selected:
        by_source[event.source_id].add(event.judgment)
    support = sorted(source for source, judgments in by_source.items()
                     if "UNIT_HERE" in judgments)
    rejection = sorted(source for source, judgments in by_source.items()
                       if "NOT_UNIT_HERE" in judgments)
    unsure = sorted(source for source, judgments in by_source.items()
                    if judgments == {"UNSURE"})
    if support and rejection:
        status = "CONFLICT"
    elif support:
        status = "MULTI_SOURCE_SUPPORT" if len(support) > 1 else "SINGLE_SOURCE_SUPPORT"
    elif rejection:
        status = "MULTI_SOURCE_REJECTION" if len(rejection) > 1 else "SINGLE_SOURCE_REJECTION"
    else:
        status = "UNKNOWN"
    return {
        "observation_id": observation_id, "start": start, "end": end,
        "status": status, "event_count": len(selected),
        "source_count": len(by_source),
        "support_sources": support, "rejection_sources": rejection,
        "unsure_sources": unsure,
        "independent_corroboration": len(support) > 1 and not rejection,
    }
