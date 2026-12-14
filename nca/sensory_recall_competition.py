"""Auditable competition among memories activated by current perception."""
from __future__ import annotations
import math
from dataclasses import dataclass
from enum import Enum
from typing import Iterable
from nca.sensory_associative_recall import SensoryAssociativeRecall

class CandidateRelationType(str, Enum):
    SUPPORTS = "supports"
    CONFLICTS = "conflicts"

class RecallCompetitionStatus(str, Enum):
    UNRESOLVED = "unresolved"
    DOMINANT = "dominant"
    AMBIGUOUS = "ambiguous"
    CO_ACTIVATED = "co_activated"

@dataclass(frozen=True)
class CandidateRelation:
    left_event_id: str
    right_event_id: str
    relation: CandidateRelationType
    evidence_ids: tuple[str, ...]

@dataclass(frozen=True)
class RankedRecallCandidate:
    event_id: str
    retrieval_score: float
    relative_score: float
    rank: int
    source_frame_ids: tuple[str, ...]

@dataclass(frozen=True)
class RecallCompetition:
    tick: int
    status: RecallCompetitionStatus
    candidates: tuple[RankedRecallCandidate, ...]
    top_score_gap: float | None
    support_relations: tuple[CandidateRelation, ...]
    conflict_relations: tuple[CandidateRelation, ...]
    unresolved_relation_pairs: tuple[tuple[str, str], ...]

def analyze_recall_competition(recall: SensoryAssociativeRecall,
    relations: Iterable[CandidateRelation] = (), *,
    minimum_candidate_score: float = 0.0, dominance_margin: float = 0.15
) -> RecallCompetition:
    """Describe retrieval competition; never rewrite memory or infer semantics."""
    if not isinstance(recall, SensoryAssociativeRecall):
        raise TypeError("recall must be a SensoryAssociativeRecall")
    for value, name in ((minimum_candidate_score, "minimum_candidate_score"),
                        (dominance_margin, "dominance_margin")):
        if (not isinstance(value, (int, float)) or isinstance(value, bool)
            or not math.isfinite(value) or not 0 <= value <= 1):
            raise ValueError(f"{name} must be between 0 and 1")
    ids = [x.event_id for x in recall.candidates]
    if any(not isinstance(x, str) or not x.strip() for x in ids):
        raise ValueError("candidate event IDs must be non-empty")
    if len(ids) != len(set(ids)):
        raise ValueError("candidate event IDs must be unique")
    eligible = []
    for item in recall.candidates:
        score = item.retrieval_score
        if (not isinstance(score, (int, float)) or isinstance(score, bool)
            or not math.isfinite(score) or not 0 <= score <= 1):
            raise ValueError("candidate retrieval scores must be between 0 and 1")
        if score >= minimum_candidate_score:
            eligible.append(item)
    eligible.sort(key=lambda x: (-x.retrieval_score, x.event_id))
    support, conflict, seen = [], [], set()
    for rel in tuple(relations):
        if not isinstance(rel, CandidateRelation):
            raise TypeError("relations must contain CandidateRelation values")
        a, b = rel.left_event_id, rel.right_event_id
        if (not isinstance(a, str) or not a.strip() or not isinstance(b, str)
            or not b.strip() or a == b):
            raise ValueError("relation endpoints must be distinct non-empty IDs")
        if a not in ids or b not in ids:
            raise ValueError("relation endpoints must refer to retrieved candidates")
        pair = tuple(sorted((a, b)))
        if pair in seen:
            raise ValueError("only one relation is allowed per candidate pair")
        seen.add(pair)
        if not isinstance(rel.relation, CandidateRelationType):
            raise ValueError("relation must be SUPPORTS or CONFLICTS")
        if (not isinstance(rel.evidence_ids, tuple) or not rel.evidence_ids
            or any(not isinstance(x, str) or not x.strip() for x in rel.evidence_ids)
            or len(rel.evidence_ids) != len(set(rel.evidence_ids))):
            raise ValueError("relation evidence IDs must be unique non-empty strings")
        (support if rel.relation is CandidateRelationType.SUPPORTS else conflict).append(rel)
    if not eligible:
        status, gap = RecallCompetitionStatus.UNRESOLVED, None
    else:
        gap = (eligible[0].retrieval_score - eligible[1].retrieval_score
               if len(eligible) > 1 else eligible[0].retrieval_score)
        active_ids = {x.event_id for x in eligible}
        has_support = any(r.left_event_id in active_ids and r.right_event_id in active_ids
                          for r in support)
        if len(eligible) == 1 or gap >= dominance_margin:
            status = RecallCompetitionStatus.DOMINANT
        elif has_support:
            status = RecallCompetitionStatus.CO_ACTIVATED
        else:
            status = RecallCompetitionStatus.AMBIGUOUS
    best = eligible[0].retrieval_score if eligible else 0.0
    ranked = tuple(RankedRecallCandidate(x.event_id, float(x.retrieval_score),
        float(x.retrieval_score) / best if best else 0.0, i + 1,
        x.sensory_association_frame_ids) for i, x in enumerate(eligible))
    active = sorted(x.event_id for x in eligible)
    unresolved = tuple((a, b) for i, a in enumerate(active) for b in active[i+1:]
                       if (a, b) not in seen)
    return RecallCompetition(recall.tick, status, ranked, gap, tuple(support),
                             tuple(conflict), unresolved)
