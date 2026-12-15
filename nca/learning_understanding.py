"""A minimal, provenance-first learning/understanding vertical slice.

This is a deterministic, restricted-text prototype. It is not general language
understanding. Both models share one append-only EpisodeLedger and FactMemory.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from uuid import uuid4

from .episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from .facts import Fact, FactMemory, parse_sentence
from .inference import InferenceEngine
from .evidence_assessment import (
    ClaimAssessment, ClaimEvidence, EvidenceAggregator, EvidenceKind,
    EvidencePolarity, EvidenceStatus,
)
from .memory_accessibility import AssociativeMemoryCandidate, MemoryAccessibility


@dataclass(frozen=True)
class LearningReceipt:
    input_event_id: str
    parse_event_id: str
    knowledge_event_id: str | None
    parse_status: str
    added_to_knowledge: bool
    origin_input_event_id: str
    evidence_assessment_event_id: str | None
    evidence_assessment_status: str | None
    knowledge_revision_event_id: str | None
    knowledge_revision_number: int | None
    knowledge_revision_status: str | None


class LearningModel:
    """Accept raw declarative text, preserve it, then create linked knowledge candidates."""

    def __init__(self, ledger: EpisodeLedger, knowledge: FactMemory, *, individual_id: str) -> None:
        if not isinstance(individual_id, str) or not individual_id.strip():
            raise ValueError("individual_id must be non-empty")
        self.ledger = ledger
        self.knowledge = knowledge
        self.individual_id = individual_id
        self._dedupe_origins: dict[tuple[str, str, str], str] = {}
        self._knowledge_events: dict[str, str] = {}
        self._input_metadata: dict[str, tuple[str, EvidenceSource]] = {}
        self._source_origin_events: dict[tuple[str, str], str] = {}
        self._evidence_aggregator = EvidenceAggregator()
        self.memory_accessibility = MemoryAccessibility(ledger)
        self._knowledge_facts: dict[str, Fact] = {}
        self._candidate_events_by_claim: dict[str, list[str]] = {}
        self._revision_event_ids: dict[str, str] = {}
        self._revision_versions: dict[str, int] = {}
        self._assessment_event_ids: dict[str, str] = {}
        self._restore_indexes()

    @staticmethod
    def claim_id_for(fact: Fact) -> str:
        """Stable identity for a proposition; polarity is deliberately excluded."""
        canonical = "\0".join((fact.subject, fact.relation, fact.object))
        return "claim:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @staticmethod
    def _evidence_kind(source: EvidenceSource) -> EvidenceKind:
        if source is EvidenceSource.USER_INPUT:
            return EvidenceKind.USER_REPORT
        if source is EvidenceSource.EXTERNAL_MATERIAL:
            return EvidenceKind.EXTERNAL_MATERIAL
        raise ValueError(f"unsupported evidence source for assessment: {source.value}")

    @staticmethod
    def _assessment_payload(assessment: ClaimAssessment) -> dict:
        return {
            "claim_id": assessment.claim_id,
            "status": assessment.status.value,
            "supporting_groups": assessment.supporting_groups,
            "refuting_groups": assessment.refuting_groups,
            "conflicting_groups": assessment.conflicting_groups,
            "insufficient_groups": assessment.insufficient_groups,
            "groups": [
                {
                    "dependence_group": group.dependence_group,
                    "status": group.status.value,
                    "evidence_ids": list(group.evidence_ids),
                    "source_ids": list(group.source_ids),
                    "origin_event_ids": list(group.origin_event_ids),
                }
                for group in assessment.groups
            ],
        }

    def _observe_candidate(self, event_id: str, fact: Fact, origin_id: str) -> ClaimAssessment:
        source_id, source = self._input_metadata[origin_id]
        evidence = ClaimEvidence(
            evidence_id=event_id,
            claim_id=self.claim_id_for(fact),
            source_id=source_id,
            origin_event_ids=self.ledger.evidence_origin_ids(origin_id),
            kind=self._evidence_kind(source),
            polarity=EvidencePolarity.SUPPORTS if fact.polarity else EvidencePolarity.REFUTES,
        )
        return self._evidence_aggregator.observe(evidence)

    def _restore_indexes(self) -> None:
        for event in self.ledger.events:
            payload = event.payload
            if event.event_type is EpisodeEventType.SOURCE_ORIGIN:
                source_id = payload.get("source_id")
                if isinstance(source_id, str):
                    self._source_origin_events[(event.source.value, source_id)] = event.event_id
            elif event.event_type is EpisodeEventType.INPUT:
                key_data = payload.get("dedupe_key")
                origin_id = payload.get("origin_input_event_id", event.event_id)
                if isinstance(key_data, list) and len(key_data) == 3:
                    self._dedupe_origins[tuple(key_data)] = origin_id
                source_id = payload.get("source_id")
                if isinstance(source_id, str) and isinstance(origin_id, str):
                    self._input_metadata[origin_id] = (source_id, event.source)
            elif event.event_type is EpisodeEventType.KNOWLEDGE_CANDIDATE:
                origin_id = payload.get("origin_input_event_id")
                fact_data = payload.get("fact")
                if isinstance(origin_id, str) and isinstance(fact_data, dict):
                    fact = Fact(**fact_data)
                    added_to_knowledge = self.knowledge.add(fact)
                    if payload.get("added_to_knowledge", added_to_knowledge):
                        if not added_to_knowledge:
                            raise ValueError("ledger marks a duplicate fact as newly added")
                        self._knowledge_facts[event.event_id] = fact
                    self._knowledge_events.setdefault(origin_id, event.event_id)
                    self._candidate_events_by_claim.setdefault(
                        self.claim_id_for(fact), []
                    ).append(event.event_id)
                    self._observe_candidate(event.event_id, fact, origin_id)
            elif event.event_type is EpisodeEventType.KNOWLEDGE_REVISION:
                claim_id = payload.get("claim_id")
                version = payload.get("revision_number")
                if isinstance(claim_id, str) and isinstance(version, int):
                    self._revision_event_ids[claim_id] = event.event_id
                    self._revision_versions[claim_id] = version
            elif event.event_type in (
                EpisodeEventType.MEMORY_ENCODING, EpisodeEventType.MEMORY_RETRIEVAL
            ):
                self.memory_accessibility.restore_event(event)
            elif event.event_type is EpisodeEventType.EVIDENCE_ASSESSMENT:
                claim_id = payload.get("claim_id")
                if isinstance(claim_id, str):
                    self._assessment_event_ids[claim_id] = event.event_id

    def evidence_assessment_for(self, fact: Fact) -> ClaimAssessment:
        return self._evidence_aggregator.assess(self.claim_id_for(fact))

    def assessment_event_for(self, fact: Fact) -> str | None:
        return self._assessment_event_ids.get(self.claim_id_for(fact))

    def revision_event_for(self, fact: Fact) -> str | None:
        return self._revision_event_ids.get(self.claim_id_for(fact))

    def revision_for(self, fact: Fact) -> dict | None:
        event_id = self.revision_event_for(fact)
        return None if event_id is None else self.ledger.get(event_id).payload

    def _append_knowledge_revision(
        self, fact: Fact, assessment: ClaimAssessment, assessment_event_id: str
    ) -> str:
        claim_id = self.claim_id_for(fact)
        previous_revision_id = self._revision_event_ids.get(claim_id)
        version = self._revision_versions.get(claim_id, 0) + 1
        candidate_event_ids = tuple(self._candidate_events_by_claim.get(claim_id, ()))
        source_origin_event_ids = set()
        for candidate_id in candidate_event_ids:
            candidate = self.ledger.get(candidate_id)
            origin_input_id = candidate.payload["origin_input_event_id"]
            source_origin_id = self.ledger.get(origin_input_id).payload["source_origin_event_id"]
            source_origin_event_ids.add(source_origin_id)
        parent_ids = {assessment_event_id}
        if previous_revision_id is not None:
            parent_ids.add(previous_revision_id)
        status = assessment.status.value
        event = self.ledger.append(
            event_id=f"knowledge-revision:{uuid4().hex}",
            event_type=EpisodeEventType.KNOWLEDGE_REVISION,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={
                "claim_id": claim_id,
                "revision_number": version,
                "previous_revision_event_id": previous_revision_id,
                "assessment_event_id": assessment_event_id,
                "candidate_event_ids": list(candidate_event_ids),
                "state_status": status,
                "resolution": (
                    "UNRESOLVED_CONFLICT" if status == EvidenceStatus.CONFLICTED.value
                    else "EVIDENCE_STATE_UPDATED"
                ),
                "evidence_origin_event_ids": sorted(source_origin_event_ids),
            },
            parent_event_ids=tuple(sorted(parent_ids)),
        )
        self._revision_event_ids[claim_id] = event.event_id
        self._revision_versions[claim_id] = version
        return event.event_id

    def learn(
        self,
        content: str,
        *,
        source: EvidenceSource = EvidenceSource.USER_INPUT,
        source_id: str,
        individual_id: str | None = None,
    ) -> LearningReceipt:
        if not isinstance(content, str) or not content.strip():
            raise ValueError("content must be non-empty text")
        if source not in (
            EvidenceSource.USER_INPUT,
            EvidenceSource.EXTERNAL_MATERIAL,
        ):
            raise ValueError("source must be USER_INPUT or EXTERNAL_MATERIAL in this prototype")
        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError("source_id must be non-empty")
        if individual_id is not None and individual_id != self.individual_id:
            raise ValueError("an individual memory cannot ingest another individual's input")
        individual_id = self.individual_id

        raw = content.strip()
        normalized = " ".join(raw.split())
        dedupe_key = (source.value, source_id, hashlib.sha256(normalized.encode("utf-8")).hexdigest())
        source_key = (source.value, source_id)
        source_origin_event_id = self._source_origin_events.get(source_key)
        if source_origin_event_id is None:
            source_origin = self.ledger.append(
                event_id=f"source-origin:{uuid4().hex}",
                event_type=EpisodeEventType.SOURCE_ORIGIN,
                source=source,
                payload={
                    "source_id": source_id,
                    "individual_id": individual_id,
                    "origin_kind": source.value,
                },
            )
            source_origin_event_id = source_origin.event_id
            self._source_origin_events[source_key] = source_origin_event_id
        origin_id = self._dedupe_origins.get(dedupe_key)
        input_id = f"input:{uuid4().hex}"
        input_payload = {
            "input_kind": "declarative_text",
            "raw_content": raw,
            "source_id": source_id,
            "individual_id": individual_id,
            "dedupe_key": list(dedupe_key),
            "origin_input_event_id": origin_id or input_id,
            "source_origin_event_id": source_origin_event_id,
            "evidence_origin_event_ids": [source_origin_event_id],
        }
        parent_ids = {source_origin_event_id}
        if origin_id is not None:
            parent_ids.add(origin_id)
        input_event = self.ledger.append(
            event_id=input_id,
            event_type=EpisodeEventType.INPUT,
            source=source,
            payload=input_payload,
            parent_event_ids=tuple(sorted(parent_ids)),
        )
        if origin_id is None:
            origin_id = input_event.event_id
            self._dedupe_origins[dedupe_key] = origin_id
        self._input_metadata.setdefault(origin_id, (source_id, source))

        parsed = parse_sentence(raw, source=origin_id)
        parse_event = self.ledger.append(
            event_id=f"parse:{uuid4().hex}",
            event_type=EpisodeEventType.PARSED_PROPOSITION,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={
                "parse_status": parsed.status,
                "reason": parsed.reason,
                "origin_input_event_id": origin_id,
                "evidence_origin_event_ids": [origin_id],
                "parsed_fact": None if parsed.fact is None else {
                    "subject": parsed.fact.subject,
                    "relation": parsed.fact.relation,
                    "object": parsed.fact.object,
                    "polarity": parsed.fact.polarity,
                },
            },
            parent_event_ids=(input_event.event_id,),
        )

        knowledge_event_id = None
        added = False
        if parsed.fact is not None:
            fact = Fact(
                parsed.fact.subject,
                parsed.fact.relation,
                parsed.fact.object,
                parsed.fact.polarity,
                parsed.fact.evidence,
                origin_id,
            )
            added = self.knowledge.add(fact)
            knowledge_event = self.ledger.append(
                event_id=f"knowledge:{uuid4().hex}",
                event_type=EpisodeEventType.KNOWLEDGE_CANDIDATE,
                source=EvidenceSource.INTERNAL_INFERENCE,
                payload={
                    "candidate_status": "RECORDED_UNVERIFIED",
                    "origin_input_event_id": origin_id,
                    "evidence_origin_event_ids": [origin_id],
                    "fact": {
                        "subject": fact.subject,
                        "relation": fact.relation,
                        "object": fact.object,
                        "polarity": fact.polarity,
                        "evidence": fact.evidence,
                        "source": fact.source,
                    },
                    "added_to_knowledge": added,
                },
                parent_event_ids=(parse_event.event_id,),
            )
            knowledge_event_id = knowledge_event.event_id
            self._knowledge_events.setdefault(origin_id, knowledge_event_id)
            claim_id = self.claim_id_for(fact)
            self._candidate_events_by_claim.setdefault(claim_id, []).append(knowledge_event_id)
            assessment = self._observe_candidate(knowledge_event_id, fact, origin_id)
            assessment_event = self.ledger.append(
                event_id=f"assessment:{uuid4().hex}",
                event_type=EpisodeEventType.EVIDENCE_ASSESSMENT,
                source=EvidenceSource.INTERNAL_INFERENCE,
                payload={
                    **self._assessment_payload(assessment),
                    "assessed_candidate_event_id": knowledge_event_id,
                    "evidence_origin_event_ids": list(self.ledger.evidence_origin_ids(origin_id)),
                },
                parent_event_ids=(knowledge_event_id,),
            )
            self._assessment_event_ids[assessment.claim_id] = assessment_event.event_id
            if added:
                revision_event_id = self._append_knowledge_revision(
                    fact, assessment, assessment_event.event_id
                )
            if added:
                self._knowledge_facts[knowledge_event_id] = fact
                cue_signature = tuple(dict.fromkeys((fact.subject, fact.relation, fact.object)))
                encoding_tick = len(self.ledger.events)
                encoding_event = self.ledger.append(
                    event_id=f"memory-encoding:{uuid4().hex}",
                    event_type=EpisodeEventType.MEMORY_ENCODING,
                    source=EvidenceSource.INTERNAL_INFERENCE,
                    payload={
                        "memory_event_id": knowledge_event_id,
                        "cue_signature": list(cue_signature),
                        "encoding_tick": encoding_tick,
                        "encoding_strength": 1.0,
                        "cue_derivation": "parsed_proposition_fields",
                    },
                    parent_event_ids=(knowledge_event_id,),
                )
                self.memory_accessibility.encode(
                    knowledge_event_id,
                    cue_signature=cue_signature,
                    tick=encoding_event.sequence,
                    encoding_strength=1.0,
                )

        assessment_status = None
        assessment_event_id = None
        revision_event_id = None
        revision_number = None
        revision_status = None
        if parsed.fact is not None:
            assessment = self.evidence_assessment_for(fact)
            assessment_status = assessment.status.value
            assessment_event_id = self.assessment_event_for(fact)
            revision_event_id = self.revision_event_for(fact)
            revision = self.revision_for(fact)
            if revision is not None:
                revision_number = revision["revision_number"]
                revision_status = revision["state_status"]

        return LearningReceipt(
            input_event_id=input_event.event_id,
            parse_event_id=parse_event.event_id,
            knowledge_event_id=knowledge_event_id,
            parse_status=parsed.status,
            added_to_knowledge=added,
            origin_input_event_id=origin_id,
            evidence_assessment_event_id=assessment_event_id,
            evidence_assessment_status=assessment_status,
            knowledge_revision_event_id=revision_event_id,
            knowledge_revision_number=revision_number,
            knowledge_revision_status=revision_status,
        )

    def knowledge_event_for_origin(self, origin_input_event_id: str) -> str | None:
        return self._knowledge_events.get(origin_input_event_id)


class UnderstandingModel:
    """Answer supported proposition questions with event-linked proof paths."""

    def __init__(self, ledger: EpisodeLedger, knowledge: FactMemory,
                 learning: LearningModel, *, individual_id: str) -> None:
        if not isinstance(individual_id, str) or not individual_id.strip():
            raise ValueError("individual_id must be non-empty")
        self.ledger = ledger
        self.knowledge = knowledge
        self.learning = learning
        self.individual_id = individual_id

    def answer_question(self, question: str, *, individual_id: str | None = None) -> dict:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be non-empty text")
        if individual_id is not None and individual_id != self.individual_id:
            raise ValueError("an individual memory cannot answer from another individual's identity")
        individual_id = self.individual_id
        query_event = self.ledger.append(
            event_id=f"query:{uuid4().hex}",
            event_type=EpisodeEventType.UNDERSTANDING_QUERY,
            source=EvidenceSource.USER_INPUT,
            payload={"question": question.strip(), "individual_id": individual_id},
        )
        question_shape = InferenceEngine(self.knowledge).answer_question(question)
        retrieval_candidates: tuple[AssociativeMemoryCandidate, ...] = ()
        retrieval_event_ids: list[str] = []
        retrieved_knowledge_event_ids: list[str] = []
        result = question_shape
        if all(isinstance(question_shape.get(key), str)
               for key in ("subject", "relation", "object")):
            cue_signature = tuple(dict.fromkeys((
                question_shape["subject"], question_shape["relation"], question_shape["object"]
            )))
            retrieval_tick = len(self.ledger.events)
            retrieval_candidates = self.learning.memory_accessibility.retrieve_associative(
                cue_signature, tick=retrieval_tick, limit=50
            )
            retrieved_knowledge_event_ids = [
                candidate.event_id for candidate in retrieval_candidates
                if candidate.event_id in self.learning._knowledge_facts
            ]
            retrieved_facts = [
                self.learning._knowledge_facts[event_id]
                for event_id in retrieved_knowledge_event_ids
            ]
            result = InferenceEngine(FactMemory(retrieved_facts)).answer_question(question)
            for candidate in retrieval_candidates:
                if candidate.event_id not in self.learning._knowledge_facts:
                    continue
                retrieval_event_ids.append(
                    self.learning.memory_accessibility.record_associative_retrieval(
                        candidate, tick=retrieval_tick, cue_signature=cue_signature
                    )
                )
        assessed_fact = None
        evidence_assessment = None
        evidence_assessment_event_id = None
        knowledge_revision = None
        knowledge_revision_event_id = None
        if all(isinstance(result.get(key), str) for key in ("subject", "relation", "object")):
            assessed_fact = Fact(
                result["subject"], result["relation"], result["object"],
                bool(result.get("polarity")) if result.get("polarity") is not None else True,
                question.strip(), "query",
            )
            assessment = self.learning.evidence_assessment_for(assessed_fact)
            evidence_assessment = self.learning._assessment_payload(assessment)
            evidence_assessment_event_id = self.learning.assessment_event_for(assessed_fact)
            knowledge_revision = self.learning.revision_for(assessed_fact)
            knowledge_revision_event_id = self.learning.revision_event_for(assessed_fact)
        epistemic_status = (
            "CONFLICTED" if result["status"] == "CONFLICT"
            or (evidence_assessment and evidence_assessment["status"] == EvidenceStatus.CONFLICTED.value)
            else "UNVERIFIED" if result.get("proofs")
            else "UNKNOWN"
        )
        premise_origins = sorted({
            fact["source"]
            for proof in result.get("proofs", [])
            for fact in proof.get("facts", [])
            if isinstance(fact.get("source"), str)
        })
        knowledge_event_ids = sorted({
            event_id for origin in premise_origins
            if (event_id := self.learning.knowledge_event_for_origin(origin)) is not None
        })
        event_type = (
            EpisodeEventType.INFERENCE if result["status"] == "DERIVED"
            else EpisodeEventType.INTERPRETATION
        )
        parent_ids = tuple(sorted(set([
            query_event.event_id, *knowledge_event_ids, *retrieval_event_ids,
            *([knowledge_revision_event_id] if knowledge_revision_event_id else [])
        ])))
        result_event = self.ledger.append(
            event_id=f"understanding:{uuid4().hex}",
            event_type=event_type,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={
                "result_status": result["status"],
                "epistemic_status": epistemic_status,
                "evidence_assessment": evidence_assessment,
                "evidence_assessment_event_id": evidence_assessment_event_id,
                "retrieved_knowledge_event_ids": retrieved_knowledge_event_ids,
                "retrieval_event_ids": retrieval_event_ids,
                "knowledge_revision": knowledge_revision,
                "knowledge_revision_event_id": knowledge_revision_event_id,
                "question": question.strip(),
                "answer": result,
                "premise_input_event_ids": premise_origins,
                "knowledge_event_ids": knowledge_event_ids,
                "evidence_origin_event_ids": premise_origins,
            },
            parent_event_ids=parent_ids,
        )
        return {
            **result,
            "epistemic_status": epistemic_status,
            "evidence_assessment": evidence_assessment,
            "evidence_assessment_event_id": evidence_assessment_event_id,
            "retrieved_knowledge_event_ids": retrieved_knowledge_event_ids,
            "retrieval_event_ids": retrieval_event_ids,
            "knowledge_revision": knowledge_revision,
            "knowledge_revision_event_id": knowledge_revision_event_id,
            "query_event_id": query_event.event_id,
            "result_event_id": result_event.event_id,
            "knowledge_event_ids": knowledge_event_ids,
            "premise_input_event_ids": premise_origins,
        }


class LearningUnderstandingSystem:
    """Wire the two models to one shared, serializable cognitive history."""

    def __init__(self, ledger: EpisodeLedger | None = None, *, individual_id: str = "individual-1") -> None:
        if not isinstance(individual_id, str) or not individual_id.strip():
            raise ValueError("individual_id must be non-empty")
        self.ledger = ledger or EpisodeLedger()
        self.individual_id = individual_id
        recorded_ids = {
            event.payload.get("individual_id") for event in self.ledger.events
            if isinstance(event.payload.get("individual_id"), str)
        }
        if recorded_ids and recorded_ids != {individual_id}:
            raise ValueError("ledger contains events from a different individual")
        self.knowledge = FactMemory()
        self.learning = LearningModel(self.ledger, self.knowledge, individual_id=individual_id)
        self.understanding = UnderstandingModel(
            self.ledger, self.knowledge, self.learning, individual_id=individual_id
        )

    def to_json(self) -> str:
        return self.ledger.to_json()

    @classmethod
    def from_json(cls, content: str, *, individual_id: str = "individual-1") -> "LearningUnderstandingSystem":
        return cls(EpisodeLedger.from_json(content), individual_id=individual_id)
