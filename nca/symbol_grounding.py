"""Conservative grounding of received symbols in an individual's own concepts.

The learner accepts only provisional concept IDs produced by the individual's
perception/concept system. It never accepts world entity IDs or semantic labels.
Co-occurrence is evidence for a symbol-concept hypothesis, not proof of meaning.
"""
from __future__ import annotations

from dataclasses import dataclass
from collections import defaultdict


@dataclass(frozen=True)
class GroundingExposure:
    exposure_id: str
    signal_signature: str
    candidate_concept_ids: tuple[str, ...]
    context_signature: str

    def __post_init__(self) -> None:
        for name in ("exposure_id", "signal_signature", "context_signature"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if any(not isinstance(item, str) or not item.strip()
               for item in self.candidate_concept_ids):
            raise ValueError("candidate concept IDs must be non-empty strings")
        if len(set(self.candidate_concept_ids)) != len(self.candidate_concept_ids):
            raise ValueError("candidate concept IDs must be unique")


@dataclass(frozen=True)
class ConceptSupport:
    concept_id: str
    exposures: int
    distinct_contexts: int


@dataclass(frozen=True)
class GroundingAssessment:
    signal_signature: str
    status: str
    concept_id: str | None
    support: tuple[ConceptSupport, ...]
    ungrounded_exposures: int
    ambiguous_exposures: int


class SymbolGroundingLearner:
    """Learn a tentative signal-to-concept link across distinct contexts.

    A link is reported as GROUNDED only after configurable repeated,
    unambiguous co-occurrence with one internal concept across multiple
    contexts. Any evidence for multiple concepts remains AMBIGUOUS; this
    prototype does not yet perform context-sensitive polysemy resolution.
    """

    def __init__(self, *, minimum_support: int = 3, minimum_contexts: int = 2):
        if not isinstance(minimum_support, int) or minimum_support < 2:
            raise ValueError("minimum_support must be an integer >= 2")
        if not isinstance(minimum_contexts, int) or minimum_contexts < 2:
            raise ValueError("minimum_contexts must be an integer >= 2")
        self.minimum_support = minimum_support
        self.minimum_contexts = minimum_contexts
        self._exposures: list[GroundingExposure] = []
        self._seen_ids: set[str] = set()

    @property
    def exposures(self) -> tuple[GroundingExposure, ...]:
        return tuple(self._exposures)

    def observe(self, exposure: GroundingExposure) -> GroundingAssessment:
        if not isinstance(exposure, GroundingExposure):
            raise TypeError("exposure must be a GroundingExposure")
        if exposure.exposure_id in self._seen_ids:
            raise ValueError(f"duplicate exposure_id: {exposure.exposure_id}")
        self._seen_ids.add(exposure.exposure_id)
        self._exposures.append(exposure)
        return self.assess(exposure.signal_signature)

    def assess(self, signal_signature: str) -> GroundingAssessment:
        if not isinstance(signal_signature, str) or not signal_signature.strip():
            raise ValueError("signal_signature must be non-empty")
        rows = [item for item in self._exposures
                if item.signal_signature == signal_signature]
        counts: dict[str, int] = defaultdict(int)
        contexts: dict[str, set[str]] = defaultdict(set)
        ungrounded = 0
        ambiguous = 0
        for item in rows:
            if not item.candidate_concept_ids:
                ungrounded += 1
            elif len(item.candidate_concept_ids) > 1:
                ambiguous += 1
            else:
                concept_id = item.candidate_concept_ids[0]
                counts[concept_id] += 1
                contexts[concept_id].add(item.context_signature)

        support = tuple(
            ConceptSupport(concept_id, counts[concept_id], len(contexts[concept_id]))
            for concept_id in sorted(counts, key=lambda key: (-counts[key], key))
        )
        if len(support) > 1:
            status, concept_id = "AMBIGUOUS", None
        elif not support:
            status = "AMBIGUOUS" if ambiguous else "UNKNOWN"
            concept_id = None
        else:
            candidate = support[0]
            if (candidate.exposures >= self.minimum_support
                    and candidate.distinct_contexts >= self.minimum_contexts):
                status, concept_id = "GROUNDED", candidate.concept_id
            else:
                status, concept_id = "INSUFFICIENT", None
        return GroundingAssessment(
            signal_signature=signal_signature,
            status=status,
            concept_id=concept_id,
            support=support,
            ungrounded_exposures=ungrounded,
            ambiguous_exposures=ambiguous,
        )
