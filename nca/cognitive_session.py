"""Orchestrate grounded reference, clarification, and append-only episode records.

This is a deterministic interaction pipeline, not a language model. Inputs are
explicit receiver-side observations; speaker-private intent is never accepted.
"""
from __future__ import annotations

from dataclasses import dataclass

from nca.clarification import (
    ClarificationProtocol,
    ClarificationRequest,
    ClarificationResult,
    PointingObservation,
)
from nca.concept_formation import ConceptAssignment, PerceptualObservation
from nca.evidence_assessment import ClaimAssessment, ClaimEvidence, EvidenceAggregator, EvidenceKind, EvidencePolarity
from nca.proposition_grounding import MeasurementOperator, ObservableProposition, evaluate_cross_modal_proposition
from nca.episode_memory import EpisodeEvent, EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.referential_interpretation import (
    ReferenceAttempt,
    ReferenceResolution,
    ReferentialInterpreter,
)
from nca.sensory_signal_bridge import SensorySignalObservation
from nca.temporal_expectation import TemporalExpectationMemory
from nca.temporal_signal_association import TemporalSignalAssociationLearner
from nca.symbol_grounding import (
    GroundingAssessment,
    GroundingExposure,
    SymbolGroundingLearner,
)


@dataclass(frozen=True)
class RecordedPerception:
    event: EpisodeEvent
    assignment: ConceptAssignment


class CognitiveInteractionSession:
    """Connect perception records to symbol learning and clarification episodes."""

    def __init__(
        self,
        *,
        grounding: SymbolGroundingLearner | None = None,
        clarification: ClarificationProtocol | None = None,
        ledger: EpisodeLedger | None = None,
        evidence_aggregator: EvidenceAggregator | None = None,
    ) -> None:
        self.grounding = grounding or SymbolGroundingLearner()
        self.clarification = clarification or ClarificationProtocol()
        self.ledger = ledger or EpisodeLedger()
        self.evidence = evidence_aggregator or EvidenceAggregator()
        self._evidence_events: dict[str, str] = {}
        self._communicated_claim_propositions: dict[str, ObservableProposition] = {}
        self.interpreter = ReferentialInterpreter(self.grounding)
        self._perception_events: dict[str, EpisodeEvent] = {}
        self._concept_events: dict[str, list[str]] = {}
        self._signal_events: dict[str, list[str]] = {}
        self._attempt_events: dict[str, str] = {}
        self._resolutions: dict[str, ReferenceResolution] = {}
        self._request_events: dict[str, str] = {}
        self._reassessment_counts: dict[str, int] = {}

    def record_sensory_signals(
        self, *, frame_id: str, signals: tuple[SensorySignalObservation, ...]
    ) -> EpisodeEvent:
        """Append raw transduced body signals without inventing semantic measurements."""
        self._validate_identifier(frame_id, "frame_id")
        if not isinstance(signals, tuple) or not signals:
            raise ValueError("signals must be a non-empty tuple")
        if any(not isinstance(item, SensorySignalObservation) for item in signals):
            raise TypeError("signals must contain SensorySignalObservation values")
        ticks = {item.source_tick for item in signals}
        if len(ticks) != 1:
            raise ValueError("one sensory event must contain exactly one source tick")
        if len({(item.modality, item.channel, item.location) for item in signals}) != len(signals):
            raise ValueError("sensory signal locations/channels must be unique within a frame")
        return self.ledger.append(
            event_id=f"sensory:{frame_id}",
            event_type=EpisodeEventType.SENSORY_SIGNAL,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={
                "frame_id": frame_id,
                "source_tick": next(iter(ticks)),
                "signals": [item.to_dict() for item in signals],
                "semantic_interpretation": None,
                "proposition_measurements": [],
            },
        )

    def learn_temporal_expectations(
        self, learner: TemporalSignalAssociationLearner,
        memory: TemporalExpectationMemory,
    ) -> tuple[EpisodeEvent, ...]:
        """Bind learned expectations to the sensory episodes used by the learner."""
        if not isinstance(learner, TemporalSignalAssociationLearner):
            raise TypeError("learner must be a TemporalSignalAssociationLearner")
        if not isinstance(memory, TemporalExpectationMemory):
            raise TypeError("memory must be a TemporalExpectationMemory")
        by_tick: dict[int, str] = {}
        for event in self.ledger.events:
            if event.event_type is EpisodeEventType.SENSORY_SIGNAL:
                tick = event.payload.get("source_tick")
                if tick in learner.observed_ticks:
                    if tick in by_tick:
                        raise ValueError("multiple sensory ledger events share one learner tick")
                    by_tick[tick] = event.event_id
        memory.learn_from(learner, ledger=self.ledger, frame_event_ids=by_tick)
        return self.record_temporal_expectation_updates(memory)

    def record_temporal_expectation_updates(
        self, memory: TemporalExpectationMemory,
    ) -> tuple[EpisodeEvent, ...]:
        """Append changed expectation snapshots while preserving their sensory lineage."""
        if not isinstance(memory, TemporalExpectationMemory):
            raise TypeError("memory must be a TemporalExpectationMemory")
        recorded: list[EpisodeEvent] = []
        prior_by_key: dict[tuple, str] = {}
        for event in self.ledger.events:
            if event.event_type is EpisodeEventType.TEMPORAL_EXPECTATION:
                payload = event.payload
                key = ((payload["source"][0], payload["source"][1], tuple(payload["source"][2])),
                       (payload["target"][0], payload["target"][1], tuple(payload["target"][2])),
                       payload["lag"])
                prior_by_key[key] = event.event_id
        for item in memory.expectations:
            key = (item.source, item.target, item.lag)
            parents = list(item.source_event_ids)
            prior_id = prior_by_key.get(key)
            if prior_id:
                parents.append(prior_id)
            payload = {
                "source": [item.source[0], item.source[1], list(item.source[2])],
                "target": [item.target[0], item.target[1], list(item.target[2])],
                "lag": item.lag, "support": item.support,
                "successes": item.successes, "misses": item.misses,
                "unobserved": item.unobserved, "confidence": item.confidence,
                "status": item.status.value, "created_tick": item.created_tick,
                "last_updated_tick": item.last_updated_tick,
                "last_evidence_tick": item.last_evidence_tick,
                "recent_successes": memory.recent_counts(item)[0],
                "recent_misses": memory.recent_counts(item)[1],
                "evidence_freshness": memory.freshness(item).value,
                "source_event_ids": list(item.source_event_ids),
                "evidence_origin_event_ids": list(item.source_event_ids),
            }
            if prior_id and self.ledger.get(prior_id).payload == payload:
                continue
            event = self.ledger.append(
                event_id=f"temporal-expectation:{len([x for x in self.ledger.events if x.event_type is EpisodeEventType.TEMPORAL_EXPECTATION])}",
                event_type=EpisodeEventType.TEMPORAL_EXPECTATION,
                source=EvidenceSource.INTERNAL_INFERENCE,
                payload=payload,
                parent_event_ids=tuple(dict.fromkeys(parents)),
            )
            recorded.append(event)
            prior_by_key[key] = event.event_id
        return tuple(recorded)

    def record_perception(
        self,
        observation: PerceptualObservation,
        assignment: ConceptAssignment,
    ) -> RecordedPerception:
        if not isinstance(observation, PerceptualObservation):
            raise TypeError("observation must be a PerceptualObservation")
        if not isinstance(assignment, ConceptAssignment):
            raise TypeError("assignment must be a ConceptAssignment")
        if assignment.observation_id != observation.observation_id:
            raise ValueError("assignment must belong to the supplied observation")
        if observation.observation_id in self._perception_events:
            raise ValueError("perception already recorded")
        parents: tuple[str, ...] = ()
        if assignment.concept_id is not None:
            prior = self._concept_events.get(assignment.concept_id, [])
            if prior:
                parents = (prior[-1],)
        event = self.ledger.append(
            event_id=f"perception:{observation.observation_id}",
            event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={
                "observation_id": observation.observation_id,
                "sequence": observation.sequence,
                "features": list(observation.features),
                "position": list(observation.position),
                "measurements": [item.to_dict() for item in observation.measurements],
                "assignment_status": assignment.status,
                "concept_id": assignment.concept_id,
                "candidate_concept_ids": [
                    item.concept_id for item in assignment.candidates
                ],
            },
            parent_event_ids=parents,
        )
        self._perception_events[observation.observation_id] = event
        if assignment.concept_id is not None:
            self._concept_events.setdefault(assignment.concept_id, []).append(event.event_id)
        return RecordedPerception(event, assignment)

    def receive_symbol(self, exposure: GroundingExposure) -> tuple[GroundingAssessment, EpisodeEvent]:
        if not isinstance(exposure, GroundingExposure):
            raise TypeError("exposure must be a GroundingExposure")
        parents: list[str] = []
        for concept_id in exposure.candidate_concept_ids:
            concept_events = self._concept_events.get(concept_id)
            if not concept_events:
                raise ValueError(
                    f"candidate concept has no recorded self-perception: {concept_id}"
                )
            parents.append(concept_events[-1])
        assessment = self.grounding.observe(exposure)
        event = self.ledger.append(
            event_id=f"communication:{exposure.exposure_id}",
            event_type=EpisodeEventType.COMMUNICATION,
            source=EvidenceSource.RECEIVED_COMMUNICATION,
            payload={
                "exposure_id": exposure.exposure_id,
                "signal_signature": exposure.signal_signature,
                "candidate_concept_ids": list(exposure.candidate_concept_ids),
                "context_signature": exposure.context_signature,
                "assessment_status": assessment.status,
            },
            parent_event_ids=tuple(dict.fromkeys(parents)),
        )
        self._signal_events.setdefault(exposure.signal_signature, []).append(event.event_id)
        return assessment, event

    def interpret_reference(self, attempt: ReferenceAttempt) -> tuple[ReferenceResolution, EpisodeEvent]:
        if not isinstance(attempt, ReferenceAttempt):
            raise TypeError("attempt must be a ReferenceAttempt")
        if attempt.attempt_id in self._attempt_events:
            raise ValueError(f"attempt already recorded: {attempt.attempt_id}")
        parents = list(self._signal_events.get(attempt.signal_signature, ()))
        for concept_id in attempt.candidate_concept_ids:
            concept_events = self._concept_events.get(concept_id)
            if not concept_events:
                raise ValueError(
                    f"candidate concept has no recorded self-perception: {concept_id}"
                )
            parents.append(concept_events[-1])
        resolution = self.interpreter.interpret(attempt)
        event = self.ledger.append(
            event_id=f"reference:{attempt.attempt_id}",
            event_type=EpisodeEventType.REFERENCE_ATTEMPT,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={
                "attempt_id": attempt.attempt_id,
                "signal_signature": attempt.signal_signature,
                "context_signature": attempt.context_signature,
                "candidate_concept_ids": list(attempt.candidate_concept_ids),
                "status": resolution.status,
                "resolved_concept_id": resolution.concept_id,
                "grounding_status": resolution.grounding_status,
            },
            parent_event_ids=tuple(dict.fromkeys(parents)),
        )
        self._attempt_events[attempt.attempt_id] = event.event_id
        self._resolutions[attempt.attempt_id] = resolution
        return resolution, event

    def request_clarification(
        self, attempt_id: str, request_id: str
    ) -> tuple[ClarificationRequest | None, EpisodeEvent | None]:
        if attempt_id not in self._resolutions:
            raise KeyError(attempt_id)
        request = self.clarification.request_for(self._resolutions[attempt_id], request_id)
        if request is None:
            return None, None
        event = self.ledger.append(
            event_id=f"clarification-request:{request_id}",
            event_type=EpisodeEventType.CLARIFICATION_REQUEST,
            source=EvidenceSource.SYSTEM_ACTION,
            payload={
                "request_id": request.request_id,
                "attempt_id": request.attempt_id,
                "signal_signature": request.signal_signature,
                "reason": request.reason,
                "candidate_concept_ids": list(request.candidate_concept_ids),
            },
            parent_event_ids=(self._attempt_events[attempt_id],),
        )
        self._request_events[request_id] = event.event_id
        return request, event

    def observe_pointing(
        self, observation: PointingObservation
    ) -> tuple[ClarificationResult, EpisodeEvent, EpisodeEvent]:
        if not isinstance(observation, PointingObservation):
            raise TypeError("observation must be a PointingObservation")
        if observation.request_id not in self._request_events:
            raise KeyError(observation.request_id)
        request = next(
            item for item in self.clarification.requests
            if item.request_id == observation.request_id
        )
        for candidate in observation.candidates:
            if candidate.concept_id not in self._concept_events:
                raise ValueError(
                    f"pointed candidate has no recorded self-perception: {candidate.concept_id}"
                )
        result = self.clarification.observe_pointing(observation)
        request_event_id = self._request_events[observation.request_id]
        gesture_event = self.ledger.append(
            event_id=f"gesture:{observation.event_id}",
            event_type=EpisodeEventType.GESTURE_OBSERVATION,
            source=EvidenceSource.OBSERVED_GESTURE,
            payload={
                "event_id": observation.event_id,
                "request_id": observation.request_id,
                "context_signature": observation.context_signature,
                "origin": list(observation.origin),
                "direction": list(observation.direction),
                "candidate_positions": [
                    {"concept_id": item.concept_id, "position": list(item.position)}
                    for item in observation.candidates
                ],
            },
            parent_event_ids=(request_event_id,),
        )
        interpretation_event = self.ledger.append(
            event_id=f"clarification-result:{observation.event_id}",
            event_type=EpisodeEventType.INTERPRETATION,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={
                "request_id": result.request_id,
                "gesture_event_id": result.event_id,
                "context_signature": result.context_signature,
                "status": result.status,
                "concept_id": result.concept_id,
                "certainty": "PROVISIONAL" if result.concept_id is not None else "UNRESOLVED",
                "matches": [
                    {"concept_id": item.concept_id, "angle_degrees": item.angle_degrees}
                    for item in result.matches
                ],
            },
            parent_event_ids=(self._attempt_events[request.attempt_id], gesture_event.event_id),
        )
        if result.concept_id is not None:
            evidence = ClaimEvidence(
                evidence_id=f"evidence:gesture:{observation.event_id}",
                claim_id=self._target_claim_id(request.attempt_id, result.concept_id),
                source_id=f"gesture:{observation.event_id}",
                origin_event_ids=self.ledger.evidence_origin_ids(gesture_event.event_id),
                kind=EvidenceKind.GESTURE,
                polarity=EvidencePolarity.SUPPORTS,
            )
            assessment = self.evidence.observe(evidence)
            evidence_event = self.ledger.append(
                event_id=f"evidence:gesture:{observation.event_id}",
                event_type=EpisodeEventType.EVIDENCE_ASSESSMENT,
                source=EvidenceSource.INTERNAL_INFERENCE,
                payload=self._assessment_payload(evidence, assessment),
                parent_event_ids=(gesture_event.event_id, interpretation_event.event_id),
            )
            self._evidence_events[evidence.evidence_id] = evidence_event.event_id
        return result, gesture_event, interpretation_event

    @staticmethod
    def _target_claim_id(attempt_id: str, concept_id: str) -> str:
        return f"reference-target:{attempt_id}:{concept_id}"

    @staticmethod
    def _assessment_payload(evidence: ClaimEvidence, assessment: ClaimAssessment) -> dict:
        return {
            "evidence_id": evidence.evidence_id,
            "claim_id": evidence.claim_id,
            "source_id": evidence.source_id,
            "origin_event_ids": list(evidence.origin_event_ids),
            "kind": evidence.kind.value,
            "polarity": evidence.polarity.value,
            "assessment_status": assessment.status.value,
            "supporting_groups": assessment.supporting_groups,
            "refuting_groups": assessment.refuting_groups,
            "conflicting_groups": assessment.conflicting_groups,
        }

    @staticmethod
    def _validate_identifier(value: str, field_name: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must be a non-empty string")

    def prepare_communication(
        self, *, message_id: str, content_signature: str,
        source_event_ids: tuple[str, ...],
        claim_proposition: ObservableProposition | None = None,
    ) -> EpisodeEvent:
        """Create an outgoing message from events actually present in this individual's ledger.

        The receiver gets only the flattened origin tokens and the observable
        message signature; sender-private intent is never included.
        """
        self._validate_identifier(message_id, "message_id")
        self._validate_identifier(content_signature, "content_signature")
        if claim_proposition is not None and not isinstance(claim_proposition, ObservableProposition):
            raise TypeError("claim_proposition must be an ObservableProposition or None")
        if not isinstance(source_event_ids, tuple) or not source_event_ids:
            raise ValueError("source_event_ids must be a non-empty tuple")
        if len(source_event_ids) != len(set(source_event_ids)):
            raise ValueError("source_event_ids must be unique")
        origins: set[str] = set()
        for event_id in source_event_ids:
            if not isinstance(event_id, str) or event_id not in {
                event.event_id for event in self.ledger.events
            }:
                raise KeyError(f"unknown local source event: {event_id}")
            origins.update(self.ledger.evidence_origin_ids(event_id))
        return self.ledger.append(
            event_id=f"communication-out:{message_id}",
            event_type=EpisodeEventType.COMMUNICATION,
            source=EvidenceSource.SYSTEM_ACTION,
            payload={
                "message_id": message_id,
                "content_signature": content_signature,
                "claim_proposition": claim_proposition.to_dict() if claim_proposition else None,
                "external_evidence_origin_event_ids": sorted(origins),
            },
            parent_event_ids=source_event_ids,
        )

    def record_received_communication(
        self, *, message_id: str, sender_id: str, content_signature: str,
        origin_event_ids: tuple[str, ...],
        claim_proposition: ObservableProposition | None = None,
    ) -> EpisodeEvent:
        """Record a received message and its transported source lineage.

        Origin tokens are claims carried by the transport envelope, not proof
        that the sender is honest or that the message content is true.
        """
        for value, name in (
            (message_id, "message_id"),
            (sender_id, "sender_id"),
            (content_signature, "content_signature"),
        ):
            self._validate_identifier(value, name)
        if claim_proposition is not None and not isinstance(claim_proposition, ObservableProposition):
            raise TypeError("claim_proposition must be an ObservableProposition or None")
        if not isinstance(origin_event_ids, tuple):            raise TypeError("origin_event_ids must be a tuple")
        if any(not isinstance(item, str) or not item.strip() for item in origin_event_ids):
            raise ValueError("origin_event_ids must contain non-empty strings")
        if len(origin_event_ids) != len(set(origin_event_ids)):
            raise ValueError("origin_event_ids must be unique")
        return self.ledger.append(
            event_id=f"communication-in:{message_id}",
            event_type=EpisodeEventType.COMMUNICATION,
            source=EvidenceSource.RECEIVED_COMMUNICATION,
            payload={
                "message_id": message_id,
                "sender_id": sender_id,
                "content_signature": content_signature,
                "claim_proposition": claim_proposition.to_dict() if claim_proposition else None,
                "external_evidence_origin_event_ids": list(origin_event_ids),
            },
        )

    def record_communicated_evidence(
        self, *, communication_event_id: str, claim_id: str,
        evidence_id: str, observation_id: str,
    ) -> tuple[ClaimAssessment, EpisodeEvent]:
        """Test an untrusted communicated proposition against local perception.

        The message itself is never counted as evidence for its own claim.
        Only a matching, sufficiently reliable local measurement can yield a
        polarity. Missing or mismatched measurements remain UNDETERMINED.
        """
        communication = self.ledger.get(communication_event_id)
        if communication.event_type != EpisodeEventType.COMMUNICATION:
            raise ValueError("communication_event_id must identify a communication event")
        if communication.source != EvidenceSource.RECEIVED_COMMUNICATION:
            raise ValueError("only a received communication can be assessed")
        proposition_data = communication.payload.get("claim_proposition")
        if not isinstance(proposition_data, dict):
            raise ValueError("received communication has no structured claim proposition")
        try:
            proposition = ObservableProposition(
                attribute=proposition_data["attribute"],
                operator=MeasurementOperator(proposition_data["operator"]),
                value=proposition_data["value"], unit=proposition_data["unit"],
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("received communication contains an invalid claim proposition") from exc
        previous = self._communicated_claim_propositions.get(claim_id)
        if previous is not None and previous != proposition:
            raise ValueError(
                "claim_id is already bound to a different communicated proposition"
            )
        result = self._assess_local_perception(
            claim_id=claim_id, evidence_id=evidence_id, observation_id=observation_id,
            proposition=proposition, kind=EvidenceKind.DIRECT_PERCEPTION,
            additional_parent_ids=(communication_event_id,),
        )
        self._communicated_claim_propositions[claim_id] = proposition
        return result

    def record_direct_evidence(
        self, *, attempt_id: str, concept_id: str, observation_id: str,
        evidence_id: str, proposition: ObservableProposition,
    ) -> tuple[ClaimAssessment, EpisodeEvent]:
        """Derive evidence polarity by comparing a typed proposition to perception."""
        if attempt_id not in self._attempt_events:
            raise KeyError(attempt_id)
        if concept_id not in self._concept_events:
            raise KeyError(concept_id)
        return self._assess_local_perception(
            claim_id=self._target_claim_id(attempt_id, concept_id),
            evidence_id=evidence_id, observation_id=observation_id,
            proposition=proposition, kind=EvidenceKind.DIRECT_PERCEPTION,
            additional_parent_ids=(self._attempt_events[attempt_id],),
        )

    def _assess_local_perception(
        self, *, claim_id: str, evidence_id: str, observation_id: str,
        proposition: ObservableProposition, kind: EvidenceKind,
        additional_parent_ids: tuple[str, ...] = (),
    ) -> tuple[ClaimAssessment, EpisodeEvent]:
        self._validate_identifier(claim_id, "claim_id")
        self._validate_identifier(evidence_id, "evidence_id")
        if observation_id not in self._perception_events:
            raise KeyError(observation_id)
        if not isinstance(proposition, ObservableProposition):
            raise TypeError("proposition must be an ObservableProposition")
        observation_event = self._perception_events[observation_id]
        cross_modal = evaluate_cross_modal_proposition(proposition, observation_event.payload.get("measurements", []))
        polarity = cross_modal.polarity
        parents = tuple(dict.fromkeys((*additional_parent_ids, observation_event.event_id)))
        if polarity is None:
            assessment = self.evidence.assess(claim_id)
            payload = {
                "evidence_id": evidence_id, "claim_id": claim_id, "kind": kind.value,
                "judgment": "UNDETERMINED",
                "reason": cross_modal.status.value,
                "proposition": proposition.to_dict(), "observation_id": observation_id,
                "cross_modal_status": cross_modal.status.value,
                "modality_judgments": [{"modality": m, "judgment": p.value if p else "UNDETERMINED"} for m, p in cross_modal.modality_judgments],
                "origin_event_ids": list(self.ledger.evidence_origin_ids(observation_event.event_id)),
                "assessment_status": assessment.status.value,
            }
        else:
            evidence = ClaimEvidence(
                evidence_id=evidence_id, claim_id=claim_id,
                source_id=f"self-perception:{observation_id}",
                origin_event_ids=self.ledger.evidence_origin_ids(observation_event.event_id),
                kind=kind, polarity=polarity,
            )
            assessment = self.evidence.observe(evidence)
            payload = self._assessment_payload(evidence, assessment)
            payload.update({"judgment": polarity.value, "proposition": proposition.to_dict(),
                            "observation_id": observation_id,
                            "cross_modal_status": cross_modal.status.value,
                            "modality_judgments": [{"modality": m, "judgment": p.value if p else "UNDETERMINED"} for m, p in cross_modal.modality_judgments]})
        event = self.ledger.append(
            event_id=f"evidence-assessment:{evidence_id}",
            event_type=EpisodeEventType.EVIDENCE_ASSESSMENT,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload=payload, parent_event_ids=parents,
        )
        self._evidence_events[evidence_id] = event.event_id
        return assessment, event

    def reassess_reference(self, attempt_id: str) -> tuple[ReferenceResolution, EpisodeEvent]:
        if attempt_id not in self._attempt_events:
            raise KeyError(attempt_id)
        resolution = self.interpreter.reassess(attempt_id)
        original = next(
            item for item in self.interpreter.attempts if item.attempt_id == attempt_id
        )
        parents = [self._attempt_events[attempt_id]]
        parents.extend(self._signal_events.get(original.signal_signature, ()))
        count = self._reassessment_counts.get(attempt_id, 0) + 1
        self._reassessment_counts[attempt_id] = count
        event = self.ledger.append(
            event_id=f"reassessment:{attempt_id}:{count}",
            event_type=EpisodeEventType.REASSESSMENT,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={
                "attempt_id": attempt_id,
                "status": resolution.status,
                "resolved_concept_id": resolution.concept_id,
                "grounding_status": resolution.grounding_status,
                "reassessment_number": count,
            },
            parent_event_ids=tuple(dict.fromkeys(parents)),
        )
        return resolution, event
