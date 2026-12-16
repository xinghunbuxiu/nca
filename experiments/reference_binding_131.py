"""Prototype 131: scoped, evidence-bearing hypotheses for individual mentions.

A mention is not a world entity. A single candidate is not proof of identity.
"""
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class ReferenceMention:
    mention_id: str
    surface: str
    episode_id: str
    evidence_refs: tuple[str, ...]

    def __post_init__(self):
        for name in ("mention_id", "surface", "episode_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        if not self.evidence_refs or any(not isinstance(x, str) or not x.strip()
                                         for x in self.evidence_refs):
            raise ValueError("evidence_refs must contain non-empty references")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("evidence references must be unique")


@dataclass(frozen=True)
class BindingAssessment:
    mention_id: str
    revision: int
    status: str
    candidate_concept_ids: tuple[str, ...]
    evidence_refs: tuple[str, ...]


class ReferenceBindingLedger:
    """Keep per-mention candidate sets and append-only reassessment history.

    CANDIDATE means only that one provisional perceptual concept is currently
    compatible with this mention in this episode. It does not assert persistent
    identity or merge concepts across episodes.
    """

    def __init__(self):
        self._mentions: dict[str, ReferenceMention] = {}
        self._history: dict[str, list[BindingAssessment]] = {}

    @property
    def mentions(self) -> tuple[ReferenceMention, ...]:
        return tuple(self._mentions.values())

    def assessments_for(self, mention_id: str) -> tuple[BindingAssessment, ...]:
        if mention_id not in self._history:
            raise KeyError(mention_id)
        return tuple(self._history[mention_id])

    def record(self, mention: ReferenceMention,
               candidate_concept_ids: Iterable[str]) -> BindingAssessment:
        if not isinstance(mention, ReferenceMention):
            raise TypeError("mention must be a ReferenceMention")
        if mention.mention_id in self._mentions:
            raise ValueError(f"duplicate mention_id: {mention.mention_id}")
        self._mentions[mention.mention_id] = mention
        self._history[mention.mention_id] = []
        return self.reassess(mention.mention_id, candidate_concept_ids)

    def reassess(self, mention_id: str,
                 candidate_concept_ids: Iterable[str],
                 evidence_refs: Iterable[str] = ()) -> BindingAssessment:
        if mention_id not in self._mentions:
            raise KeyError(mention_id)
        supplied = tuple(candidate_concept_ids)
        if any(not isinstance(x, str) or not x.strip() for x in supplied):
            raise ValueError("candidate concept IDs must be non-empty strings")
        candidates = tuple(sorted(set(supplied)))
        additional = tuple(evidence_refs)
        if any(not isinstance(x, str) or not x.strip() for x in additional):
            raise ValueError("evidence references must be non-empty strings")
        mention = self._mentions[mention_id]
        refs = tuple(dict.fromkeys(mention.evidence_refs + additional))
        status = ("UNKNOWN" if not candidates else
                  "CANDIDATE" if len(candidates) == 1 else "AMBIGUOUS")
        assessment = BindingAssessment(
            mention_id=mention_id,
            revision=len(self._history[mention_id]) + 1,
            status=status,
            candidate_concept_ids=candidates,
            evidence_refs=refs,
        )
        self._history[mention_id].append(assessment)
        return assessment
