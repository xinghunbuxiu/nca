"""Apply an individual's learned symbol-concept links to new perceptual scenes.

This layer resolves only against concept candidates already produced by the
individual's own perception system. It never reads world identity or speaker
intent. A learned link absent from the current candidate set is reported as
not present in current perception, not as a false statement.
"""
from __future__ import annotations

from dataclasses import dataclass

from nca.symbol_grounding import SymbolGroundingLearner


@dataclass(frozen=True)
class ReferenceAttempt:
    attempt_id: str
    signal_signature: str
    candidate_concept_ids: tuple[str, ...]
    context_signature: str

    def __post_init__(self) -> None:
        for name in ("attempt_id", "signal_signature", "context_signature"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if any(not isinstance(item, str) or not item.strip()
               for item in self.candidate_concept_ids):
            raise ValueError("candidate concept IDs must be non-empty strings")
        if len(set(self.candidate_concept_ids)) != len(self.candidate_concept_ids):
            raise ValueError("candidate concept IDs must be unique")


@dataclass(frozen=True)
class ReferenceResolution:
    attempt_id: str
    signal_signature: str
    context_signature: str
    status: str
    concept_id: str | None
    candidate_concept_ids: tuple[str, ...]
    grounding_status: str


class ReferentialInterpreter:
    """Use grounded signals in new scenes while preserving unresolved cases."""

    def __init__(self, grounding: SymbolGroundingLearner) -> None:
        if not isinstance(grounding, SymbolGroundingLearner):
            raise TypeError("grounding must be a SymbolGroundingLearner")
        self._grounding = grounding
        self._attempts: dict[str, ReferenceAttempt] = {}

    @property
    def attempts(self) -> tuple[ReferenceAttempt, ...]:
        return tuple(self._attempts.values())

    def interpret(self, attempt: ReferenceAttempt) -> ReferenceResolution:
        if not isinstance(attempt, ReferenceAttempt):
            raise TypeError("attempt must be a ReferenceAttempt")
        if attempt.attempt_id in self._attempts:
            raise ValueError(f"duplicate attempt_id: {attempt.attempt_id}")
        self._attempts[attempt.attempt_id] = attempt
        return self._resolve(attempt)

    def reassess(self, attempt_id: str) -> ReferenceResolution:
        """Re-evaluate an old scene after the individual's knowledge changes."""
        if attempt_id not in self._attempts:
            raise KeyError(attempt_id)
        return self._resolve(self._attempts[attempt_id])

    def _resolve(self, attempt: ReferenceAttempt) -> ReferenceResolution:
        assessment = self._grounding.assess(attempt.signal_signature)
        concept_id: str | None = None
        if assessment.status == "AMBIGUOUS":
            status = "AMBIGUOUS"
        elif assessment.status != "GROUNDED":
            status = "UNRESOLVED"
        elif not attempt.candidate_concept_ids:
            status = "NO_PERCEIVED_CANDIDATES"
        elif assessment.concept_id in attempt.candidate_concept_ids:
            status = "RESOLVED"
            concept_id = assessment.concept_id
        else:
            status = "NOT_IN_CURRENT_PERCEPTION"
        return ReferenceResolution(
            attempt_id=attempt.attempt_id,
            signal_signature=attempt.signal_signature,
            context_signature=attempt.context_signature,
            status=status,
            concept_id=concept_id,
            candidate_concept_ids=attempt.candidate_concept_ids,
            grounding_status=assessment.status,
        )
