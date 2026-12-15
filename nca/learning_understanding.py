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
from .memory_accessibility import AssociativeMemoryCandidate, CognitiveTime, MemoryAccessibility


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

    def __init__(self, ledger: EpisodeLedger, knowledge: FactMemory, *, individual_id: str,
                 cognitive_time: CognitiveTime | None = None) -> None:
        if not isinstance(individual_id, str) or not individual_id.strip():
            raise ValueError("individual_id must be non-empty")
        self.ledger = ledger
        self.knowledge = knowledge
        self.individual_id = individual_id
        self.cognitive_time = cognitive_time or CognitiveTime(ledger)
        self._dedupe_origins: dict[tuple[str, str, str], str] = {}
        self._knowledge_events: dict[str, str] = {}
        self._input_metadata: dict[str, tuple[str, EvidenceSource]] = {}
        self._source_origin_events: dict[tuple[str, str], str] = {}
        self._source_status_by_origin: dict[str, str] = {}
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
        if source is EvidenceSource.INTERNAL_INFERENCE:
            return EvidenceKind.INFERENCE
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

    def _active_candidate_origin_ids(
        self, candidate_event_id: str, visited: set[str] | None = None
    ) -> tuple[str, ...]:
        """Resolve only active source roots along viable proof paths."""
        visited = set() if visited is None else set(visited)
        if candidate_event_id in visited:
            return ()
        visited.add(candidate_event_id)
        candidate = self.ledger.get(candidate_event_id)
        origin_input_id = candidate.payload.get("origin_input_event_id")
        if not isinstance(origin_input_id, str):
            return ()
        input_event = self.ledger.get(origin_input_id)
        source_origin_id = input_event.payload.get("source_origin_event_id")
        if not isinstance(source_origin_id, str):
            return ()
        source_origin = self.ledger.get(source_origin_id)
        if source_origin.source is not EvidenceSource.INTERNAL_INFERENCE:
            if self._source_status_by_origin.get(source_origin_id, "ACTIVE") != "ACTIVE":
                return ()
            return (f"{self.ledger.origin_namespace}:{source_origin_id}",)

        dependency = self._candidate_dependency(candidate_event_id)
        if dependency is None:
            return ()
        fact_data = candidate.payload.get("fact")
        if not isinstance(fact_data, dict):
            return ()
        candidate_polarity = bool(fact_data.get("polarity", True))
        latest = self._latest_reassessment(dependency.event_id)
        assessment_rows = (
            latest.payload.get("proof_path_assessments", [])
            if latest is not None
            else dependency.payload.get("proof_path_assessments", [])
        )
        path_states = {
            row.get("proof_path_id"): row.get("status")
            for row in assessment_rows if isinstance(row, dict)
        }
        origins: set[str] = set()
        for path in dependency.payload.get("proof_paths", []):
            if path.get("polarity") is not candidate_polarity:
                continue
            state = path_states.get(path.get("proof_path_id"), "UNVERIFIED")
            if state not in ("SUPPORTED", "UNVERIFIED"):
                continue
            for premise_id in path.get("premise_candidate_event_ids", []):
                origins.update(self._active_candidate_origin_ids(premise_id, visited))
        return tuple(sorted(origins))

    def _observe_candidate(self, event_id: str, fact: Fact, origin_id: str) -> ClaimAssessment:
        source_id, source = self._input_metadata[origin_id]
        active_origins = self._active_candidate_origin_ids(event_id)
        if not active_origins:
            return self._evidence_aggregator.assess(self.claim_id_for(fact))
        evidence = ClaimEvidence(
            evidence_id=event_id,
            claim_id=self.claim_id_for(fact),
            source_id=source_id,
            origin_event_ids=active_origins,
            kind=self._evidence_kind(source),
            polarity=EvidencePolarity.SUPPORTS if fact.polarity else EvidencePolarity.REFUTES,
        )
        return self._evidence_aggregator.observe(evidence)

    def _rebuild_evidence_aggregator(self) -> None:
        """Rebuild the active evidence projection from immutable ledger events."""
        aggregator = EvidenceAggregator(
            minimum_independent_groups=self._evidence_aggregator.minimum_independent_groups
        )
        for claim_candidates in self._candidate_events_by_claim.values():
            for candidate_id in claim_candidates:
                candidate = self.ledger.get(candidate_id)
                origin_id = candidate.payload["origin_input_event_id"]
                input_event = self.ledger.get(origin_id)
                source_origin_id = input_event.payload["source_origin_event_id"]
                if self._source_status_by_origin.get(source_origin_id, "ACTIVE") != "ACTIVE":
                    continue
                fact = Fact(**candidate.payload["fact"])
                source_id, source = self._input_metadata[origin_id]
                active_origins = self._active_candidate_origin_ids(candidate_id)
                if not active_origins:
                    continue
                aggregator.observe(ClaimEvidence(
                    evidence_id=candidate_id,
                    claim_id=self.claim_id_for(fact),
                    source_id=source_id,
                    origin_event_ids=active_origins,
                    kind=self._evidence_kind(source),
                    polarity=(
                        EvidencePolarity.SUPPORTS if fact.polarity
                        else EvidencePolarity.REFUTES
                    ),
                ))
        self._evidence_aggregator = aggregator

    def _restore_indexes(self) -> None:
        for event in self.ledger.events:
            payload = event.payload
            if event.event_type is EpisodeEventType.SOURCE_ORIGIN:
                source_id = payload.get("source_id")
                if isinstance(source_id, str):
                    self._source_origin_events[(event.source.value, source_id)] = event.event_id
                    self._source_status_by_origin.setdefault(event.event_id, "ACTIVE")
            elif event.event_type is EpisodeEventType.SOURCE_STATUS_CHANGE:
                source_origin_id = payload.get("source_origin_event_id")
                status = payload.get("status")
                if isinstance(source_origin_id, str) and status in ("ACTIVE", "WITHDRAWN"):
                    self._source_status_by_origin[source_origin_id] = status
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
        self._rebuild_evidence_aggregator()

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
        provenance_parent_event_id: str | None = None,
    ) -> LearningReceipt:
        if not isinstance(content, str) or not content.strip():
            raise ValueError("content must be non-empty text")
        if source not in (
            EvidenceSource.USER_INPUT,
            EvidenceSource.EXTERNAL_MATERIAL,
            EvidenceSource.INTERNAL_INFERENCE,
        ):
            raise ValueError("unsupported evidence source")
        if source is EvidenceSource.INTERNAL_INFERENCE:
            if not isinstance(provenance_parent_event_id, str) or not provenance_parent_event_id.strip():
                raise ValueError("internal inference learning requires a provenance parent")
            provenance_parent = self.ledger.get(provenance_parent_event_id)
            if (provenance_parent.event_type not in (
                    EpisodeEventType.INFERENCE, EpisodeEventType.INTERPRETATION
                ) or "answer" not in provenance_parent.payload
                    or provenance_parent.payload.get("result_status") != "DERIVED"):
                raise ValueError("provenance parent must be a derived inference event")
        elif provenance_parent_event_id is not None:
            raise ValueError("provenance parent is only valid for internal inference")
        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError("source_id must be non-empty")
        if individual_id is not None and individual_id != self.individual_id:
            raise ValueError("an individual memory cannot ingest another individual's input")
        individual_id = self.individual_id

        raw = content.strip()
        if source is EvidenceSource.INTERNAL_INFERENCE:
            parent_answer = provenance_parent.payload["answer"]
            parsed_parent = parent_answer.get("subject"), parent_answer.get("relation"), parent_answer.get("object"), parent_answer.get("polarity", True)
            parsed_input = parse_sentence(raw)
            if parsed_input.fact is None or (
                parsed_input.fact.subject, parsed_input.fact.relation,
                parsed_input.fact.object, parsed_input.fact.polarity
            ) != parsed_parent:
                raise ValueError("learned conclusion does not match its inference parent")
        normalized = " ".join(raw.split())
        dedupe_key = (source.value, source_id, hashlib.sha256(normalized.encode("utf-8")).hexdigest())
        source_key = (source.value, source_id)
        source_origin_event_id = self._source_origin_events.get(source_key)
        if source_origin_event_id is not None and (
            self._source_status_by_origin.get(source_origin_event_id, "ACTIVE") != "ACTIVE"
        ):
            raise ValueError("cannot ingest from a withdrawn source; restore it or use a new source_id")
        if source_origin_event_id is None:
            source_origin = self.ledger.append(
                event_id=f"source-origin:{uuid4().hex}",
                event_type=EpisodeEventType.SOURCE_ORIGIN,
                source=source,
                payload={
                    "source_id": source_id,
                    "individual_id": individual_id,
                    "origin_kind": source.value,
                    **({
                        "evidence_origin_event_ids": [provenance_parent_event_id]
                    } if provenance_parent_event_id is not None else {}),
                },
                parent_event_ids=(
                    (provenance_parent_event_id,)
                    if provenance_parent_event_id is not None else ()
                ),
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
                    "evidence_origin_event_ids": [
                        self.ledger.get(origin_id).payload["source_origin_event_id"]
                    ],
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
                encoding_tick = self.cognitive_time.current_tick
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
                    tick=encoding_tick,
                    encoding_strength=1.0,
                )

        if parsed.fact is not None:
            self._reassess_dependent_inferences(self.claim_id_for(fact))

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

    def _latest_reassessment(self, inference_event_id: str):
        return next((
            event for event in reversed(self.ledger.events)
            if event.event_type is EpisodeEventType.REASSESSMENT
            and event.payload.get("inference_event_id") == inference_event_id
        ), None)

    def _candidate_dependency(self, candidate_event_id: str):
        """Return the upstream inference when a candidate was learned internally."""
        candidate = self.ledger.get(candidate_event_id)
        origin_input_id = candidate.payload.get("origin_input_event_id")
        if not isinstance(origin_input_id, str):
            return None
        input_event = self.ledger.get(origin_input_id)
        source_origin_id = input_event.payload.get("source_origin_event_id")
        if not isinstance(source_origin_id, str):
            return None
        source_origin = self.ledger.get(source_origin_id)
        if source_origin.source is not EvidenceSource.INTERNAL_INFERENCE:
            return None
        parents = [
            self.ledger.get(parent_id) for parent_id in source_origin.parent_event_ids
        ]
        if len(parents) != 1 or parents[0].event_type not in (
            EpisodeEventType.INFERENCE, EpisodeEventType.INTERPRETATION
        ):
            raise ValueError("internal candidate has invalid inference dependency")
        if parents[0].payload.get("result_status") != "DERIVED":
            raise ValueError("internal candidate dependency is not a derived result")
        return parents[0]

    @staticmethod
    def _dependency_status_to_evidence(status: str) -> EvidenceStatus:
        mapping = {
            "UNVERIFIED": EvidenceStatus.INSUFFICIENT,
            "SUPPORTED": EvidenceStatus.SUPPORTED,
            "CONFLICTED": EvidenceStatus.CONFLICTED,
            "INVALIDATED": EvidenceStatus.REFUTED,
            "REFUTED": EvidenceStatus.REFUTED,
        }
        if status not in mapping:
            raise ValueError(f"unsupported upstream inference status: {status}")
        return mapping[status]

    def _effective_premise_assessment(self, candidate_event_id: str):
        candidate = self.ledger.get(candidate_event_id)
        fact_data = candidate.payload.get("fact")
        if not isinstance(fact_data, dict):
            raise ValueError("premise candidate has no fact")
        fact = Fact(**fact_data)
        dependency = self._candidate_dependency(candidate_event_id)
        if dependency is None:
            return (
                self.evidence_assessment_for(fact),
                self.assessment_event_for(fact),
                None,
                None,
            )

        latest = self._latest_reassessment(dependency.event_id)
        inherited_status = (
            latest.payload["current_status"] if latest is not None
            else dependency.payload.get("premise_evidence_status", "UNVERIFIED")
        )
        assessment = self.evidence_assessment_for(fact)
        return (
            assessment,
            self.assessment_event_for(fact),
            dependency.event_id,
            (latest.event_id if latest is not None else None, inherited_status),
        )

    @staticmethod
    def _aggregate_proof_path_assessments(rows: list[dict]) -> str:
        """Aggregate viable alternative paths without letting one failed path erase another."""
        supported = [row for row in rows if row.get("status") == "SUPPORTED"]
        supported_polarities = {row.get("polarity") for row in supported}
        conflicted_polarities = {
            row.get("polarity") for row in rows
            if row.get("status") == "CONFLICTED"
        }
        if len(supported_polarities) > 1:
            return "CONFLICTED"
        if supported_polarities:
            if any(polarity not in supported_polarities for polarity in conflicted_polarities):
                return "CONFLICTED"
            return "SUPPORTED" if supported_polarities == {True} else "REFUTED"
        if conflicted_polarities:
            return "CONFLICTED"
        if rows and all(row.get("status") == "INVALIDATED" for row in rows):
            return "INVALIDATED"
        return "UNVERIFIED"

    def _candidate_polarity_status(self, fact: Fact) -> EvidenceStatus:
        """Interpret claim-level evidence relative to this candidate's polarity."""
        assessment = self.evidence_assessment_for(fact)
        if assessment.status is EvidenceStatus.CONFLICTED:
            return EvidenceStatus.CONFLICTED
        if fact.polarity:
            return assessment.status
        if assessment.status is EvidenceStatus.REFUTED:
            return EvidenceStatus.SUPPORTED
        if assessment.status is EvidenceStatus.SUPPORTED:
            return EvidenceStatus.REFUTED
        return assessment.status

    def _proof_path_assessments(self, proof_paths: list[dict]) -> list[dict]:
        """Assess each proof path independently; never flatten alternative proofs."""
        rows = []
        for path in proof_paths:
            statuses = []
            for candidate_id in path.get("premise_candidate_event_ids", []):
                _, _, dependency_id, inherited = self._effective_premise_assessment(candidate_id)
                if dependency_id is not None and inherited is not None:
                    statuses.append(self._dependency_status_to_evidence(inherited[1]))
                else:
                    candidate = self.ledger.get(candidate_id)
                    fact_data = candidate.payload.get("fact")
                    if not isinstance(fact_data, dict):
                        raise ValueError("proof path candidate has no fact")
                    statuses.append(self._candidate_polarity_status(Fact(**fact_data)))
            if any(status is EvidenceStatus.CONFLICTED for status in statuses):
                state = "CONFLICTED"
            elif any(status is EvidenceStatus.REFUTED for status in statuses):
                state = "INVALIDATED"
            elif statuses and all(status is EvidenceStatus.SUPPORTED for status in statuses):
                state = "SUPPORTED"
            else:
                state = "UNVERIFIED"
            rows.append({
                "proof_path_id": path["proof_path_id"],
                "polarity": path["polarity"],
                "premise_candidate_event_ids": list(path["premise_candidate_event_ids"]),
                "status": state,
            })
        return rows

    def _reassess_dependent_inferences(self, changed_claim_id: str) -> None:
        """Reassess dependent inferences breadth-first and propagate changed states."""
        pending_claims = [changed_claim_id]
        processed_claims: set[str] = set()
        processed_inferences: set[str] = set()

        while pending_claims:
            claim_id = pending_claims.pop(0)
            if claim_id in processed_claims:
                continue
            processed_claims.add(claim_id)
            claim_candidate_ids = set(self._candidate_events_by_claim.get(claim_id, ()))

            for inference in self.ledger.events:
                if (inference.event_type not in (
                        EpisodeEventType.INFERENCE, EpisodeEventType.INTERPRETATION
                    ) or inference.payload.get("result_status") != "DERIVED"
                        or inference.event_id in processed_inferences):
                    continue
                premise_ids = inference.payload.get("knowledge_event_ids", [])
                if not claim_candidate_ids.intersection(premise_ids):
                    continue
                processed_inferences.add(inference.event_id)

                premise_assessments = []
                assessment_event_ids = []
                candidate_event_ids = []
                dependency_inference_ids = []
                dependency_reassessment_ids = []
                effective_statuses = []

                for candidate_id in premise_ids:
                    candidate = self.ledger.get(candidate_id)
                    fact_data = candidate.payload.get("fact")
                    if not isinstance(fact_data, dict):
                        continue
                    fact = Fact(**fact_data)
                    assessment, assessment_id, dependency_id, inherited = (
                        self._effective_premise_assessment(candidate_id)
                    )
                    if assessment_id is not None:
                        assessment_event_ids.append(assessment_id)
                    candidate_event_ids.append(candidate_id)

                    if dependency_id is not None and inherited is not None:
                        dependency_inference_ids.append(dependency_id)
                        reassessment_id, inherited_status = inherited
                        if reassessment_id is not None:
                            dependency_reassessment_ids.append(reassessment_id)
                        effective_status = self._dependency_status_to_evidence(
                            inherited_status
                        )
                    else:
                        effective_status = assessment.status

                    effective_statuses.append(effective_status)
                    premise_assessments.append({
                        "candidate_event_id": candidate_id,
                        "claim_id": self.claim_id_for(fact),
                        "status": effective_status.value,
                        "evidence_aggregator_status": assessment.status.value,
                        "dependency_inference_event_id": dependency_id,
                    })

                if not effective_statuses:
                    continue
                latest = self._latest_reassessment(inference.event_id)
                previous_status = (
                    latest.payload.get("current_status") if latest is not None
                    else inference.payload.get("premise_evidence_status", "UNVERIFIED")
                )
                proof_paths = inference.payload.get("proof_paths", [])
                path_assessments = self._proof_path_assessments(proof_paths)
                current_status = self._aggregate_proof_path_assessments(path_assessments)
                previous_path_states = {
                    row.get("proof_path_id"): row.get("status")
                    for row in (
                        latest.payload.get("proof_path_assessments", [])
                        if latest is not None
                        else inference.payload.get("proof_path_assessments", [])
                    )
                    if isinstance(row, dict)
                }
                path_state_changed = any(
                    previous_path_states.get(row["proof_path_id"]) != row["status"]
                    for row in path_assessments
                )
                if current_status == previous_status and not path_state_changed:
                    continue

                parent_ids = tuple(sorted(set([
                    inference.event_id,
                    *candidate_event_ids,
                    *assessment_event_ids,
                    *dependency_inference_ids,
                    *dependency_reassessment_ids,
                ])))
                self.ledger.append(
                    event_id=f"reassessment:{uuid4().hex}",
                    event_type=EpisodeEventType.REASSESSMENT,
                    source=EvidenceSource.INTERNAL_INFERENCE,
                    payload={
                        "inference_event_id": inference.event_id,
                        "previous_status": previous_status,
                        "current_status": current_status,
                        "trigger_claim_id": claim_id,
                        "premise_assessments": premise_assessments,
                        "premise_candidate_event_ids": candidate_event_ids,
                        "assessment_event_ids": assessment_event_ids,
                        "dependency_inference_event_ids": sorted(set(dependency_inference_ids)),
                        "dependency_reassessment_event_ids": sorted(set(dependency_reassessment_ids)),
                        "proof_path_assessments": path_assessments,
                        "reassessment_kind": (
                            "PROOF_PATH_STATE_CHANGE" if path_state_changed
                            else "PREMISE_EVIDENCE_CHANGE"
                        ),
                    },
                    parent_event_ids=parent_ids,
                )

                # A changed inference can itself be a premise of later inferences.
                answer = inference.payload.get("answer", {})
                if all(isinstance(answer.get(key), str) for key in (
                    "subject", "relation", "object"
                )):
                    conclusion = Fact(
                        answer["subject"], answer["relation"], answer["object"],
                        bool(answer.get("polarity", True)), "inference", inference.event_id,
                    )
                    conclusion_claim_id = self.claim_id_for(conclusion)
                    internally_derived_candidates = [
                        candidate_id
                        for candidate_id in self._candidate_events_by_claim.get(
                            conclusion_claim_id, ()
                        )
                        if (
                            (dependency := self._candidate_dependency(candidate_id))
                            is not None
                            and dependency.event_id == inference.event_id
                        )
                    ]
                    if internally_derived_candidates:
                        pending_claims.append(conclusion_claim_id)

    def withdraw_source(
        self,
        source_id: str,
        *,
        source: EvidenceSource = EvidenceSource.EXTERNAL_MATERIAL,
        reason: str = "",
    ) -> dict:
        """Withdraw one source's current evidential force without deleting its history."""
        if source not in (EvidenceSource.USER_INPUT, EvidenceSource.EXTERNAL_MATERIAL):
            raise ValueError("only externally supplied sources can be withdrawn")
        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError("source_id must be non-empty")
        if not isinstance(reason, str):
            raise TypeError("reason must be text")
        source_origin_id = self._source_origin_events.get((source.value, source_id))
        if source_origin_id is None:
            raise KeyError(f"unknown source: {source.value}:{source_id}")
        current_status = self._source_status_by_origin.get(source_origin_id, "ACTIVE")
        if current_status == "WITHDRAWN":
            raise ValueError("source is already withdrawn")

        affected: dict[str, Fact] = {}
        previous_statuses: dict[str, str] = {}
        for claim_id, candidate_ids in self._candidate_events_by_claim.items():
            for candidate_id in candidate_ids:
                candidate = self.ledger.get(candidate_id)
                origin_input_id = candidate.payload["origin_input_event_id"]
                input_event = self.ledger.get(origin_input_id)
                if input_event.payload.get("source_origin_event_id") == source_origin_id:
                    fact = Fact(**candidate.payload["fact"])
                    affected[claim_id] = fact
                    previous_statuses.setdefault(
                        claim_id, self.evidence_assessment_for(fact).status.value
                    )

        if not affected:
            raise ValueError("source has no recorded knowledge candidates")

        status_event = self.ledger.append(
            event_id=f"source-status:{uuid4().hex}",
            event_type=EpisodeEventType.SOURCE_STATUS_CHANGE,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={
                "source_origin_event_id": source_origin_id,
                "source_id": source_id,
                "source_kind": source.value,
                "previous_status": "ACTIVE",
                "status": "WITHDRAWN",
                "reason": reason.strip(),
            },
            parent_event_ids=(source_origin_id,),
        )
        self._source_status_by_origin[source_origin_id] = "WITHDRAWN"
        self._rebuild_evidence_aggregator()

        changed_claims = []
        for claim_id, fact in affected.items():
            assessment = self.evidence_assessment_for(fact)
            status_changed = assessment.status.value != previous_statuses[claim_id]
            candidate_ids = tuple(self._candidate_events_by_claim[claim_id])
            assessment_event = self.ledger.append(
                event_id=f"assessment:{uuid4().hex}",
                event_type=EpisodeEventType.EVIDENCE_ASSESSMENT,
                source=EvidenceSource.INTERNAL_INFERENCE,
                payload={
                    **self._assessment_payload(assessment),
                    "assessed_candidate_event_ids": list(candidate_ids),
                    "source_status_change_event_id": status_event.event_id,
                },
                parent_event_ids=tuple(sorted((*candidate_ids, status_event.event_id))),
            )
            self._assessment_event_ids[claim_id] = assessment_event.event_id
            self._append_knowledge_revision(fact, assessment, assessment_event.event_id)
            if status_changed:
                self._reassess_dependent_inferences(claim_id)
            changed_claims.append({
                "claim_id": claim_id,
                "previous_status": previous_statuses[claim_id],
                "current_status": assessment.status.value,
                "status_changed": status_changed,
            })

        self._rebuild_evidence_aggregator()
        return {
            "source_status_event_id": status_event.event_id,
            "source_origin_event_id": source_origin_id,
            "status": "WITHDRAWN",
            "changed_claims": changed_claims,
        }

    def restore_source(
        self,
        source_id: str,
        *,
        source: EvidenceSource = EvidenceSource.EXTERNAL_MATERIAL,
        reason: str = "",
    ) -> dict:
        """Restore a previously withdrawn source as a new append-only status event."""
        if source not in (EvidenceSource.USER_INPUT, EvidenceSource.EXTERNAL_MATERIAL):
            raise ValueError("only externally supplied sources can be restored")
        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError("source_id must be non-empty")
        if not isinstance(reason, str):
            raise TypeError("reason must be text")
        source_origin_id = self._source_origin_events.get((source.value, source_id))
        if source_origin_id is None:
            raise KeyError(f"unknown source: {source.value}:{source_id}")
        current_status = self._source_status_by_origin.get(source_origin_id, "ACTIVE")
        if current_status != "WITHDRAWN":
            raise ValueError("only a withdrawn source can be restored")

        affected: dict[str, Fact] = {}
        previous_statuses: dict[str, str] = {}
        for claim_id, candidate_ids in self._candidate_events_by_claim.items():
            for candidate_id in candidate_ids:
                candidate = self.ledger.get(candidate_id)
                origin_input_id = candidate.payload["origin_input_event_id"]
                input_event = self.ledger.get(origin_input_id)
                if input_event.payload.get("source_origin_event_id") == source_origin_id:
                    fact = Fact(**candidate.payload["fact"])
                    affected[claim_id] = fact
                    previous_statuses.setdefault(
                        claim_id, self.evidence_assessment_for(fact).status.value
                    )
        if not affected:
            raise ValueError("source has no recorded knowledge candidates")

        status_event = self.ledger.append(
            event_id=f"source-status:{uuid4().hex}",
            event_type=EpisodeEventType.SOURCE_STATUS_CHANGE,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={
                "source_origin_event_id": source_origin_id,
                "source_id": source_id,
                "source_kind": source.value,
                "previous_status": "WITHDRAWN",
                "status": "ACTIVE",
                "reason": reason.strip(),
            },
            parent_event_ids=(source_origin_id,),
        )
        self._source_status_by_origin[source_origin_id] = "ACTIVE"
        self._rebuild_evidence_aggregator()

        changed_claims = []
        for claim_id, fact in affected.items():
            assessment = self.evidence_assessment_for(fact)
            status_changed = assessment.status.value != previous_statuses[claim_id]
            candidate_ids = tuple(self._candidate_events_by_claim[claim_id])
            assessment_event = self.ledger.append(
                event_id=f"assessment:{uuid4().hex}",
                event_type=EpisodeEventType.EVIDENCE_ASSESSMENT,
                source=EvidenceSource.INTERNAL_INFERENCE,
                payload={
                    **self._assessment_payload(assessment),
                    "assessed_candidate_event_ids": list(candidate_ids),
                    "source_status_change_event_id": status_event.event_id,
                },
                parent_event_ids=tuple(sorted((*candidate_ids, status_event.event_id))),
            )
            self._assessment_event_ids[claim_id] = assessment_event.event_id
            self._append_knowledge_revision(fact, assessment, assessment_event.event_id)
            if status_changed:
                self._reassess_dependent_inferences(claim_id)
            changed_claims.append({
                "claim_id": claim_id,
                "previous_status": previous_statuses[claim_id],
                "current_status": assessment.status.value,
                "status_changed": status_changed,
            })

        self._rebuild_evidence_aggregator()
        return {
            "source_status_event_id": status_event.event_id,
            "source_origin_event_id": source_origin_id,
            "status": "ACTIVE",
            "changed_claims": changed_claims,
        }

    def correct_source(
        self,
        source_id: str,
        replacement_content: str,
        *,
        replacement_source_id: str,
        source: EvidenceSource = EvidenceSource.EXTERNAL_MATERIAL,
        reason: str = "",
    ) -> LearningReceipt:
        """Withdraw a source and ingest its replacement under a distinct source identity."""
        if not isinstance(replacement_source_id, str) or not replacement_source_id.strip():
            raise ValueError("replacement_source_id must be non-empty")
        if replacement_source_id == source_id:
            raise ValueError("replacement source must have a distinct source_id")
        if (source, replacement_source_id) in self._source_origin_events:
            raise ValueError("replacement source_id is already registered")
        parsed_replacement = parse_sentence(replacement_content, source="correction-preview")
        if parsed_replacement.fact is None:
            raise ValueError("replacement content must parse as a supported proposition")
        self.withdraw_source(source_id, source=source, reason=reason)
        return self.learn(
            replacement_content, source=source, source_id=replacement_source_id
        )

    def learn_from_inference(self, inference_event_id: str, content: str) -> LearningReceipt:
        """Re-encode a derived conclusion without creating independent evidence."""
        if not isinstance(inference_event_id, str) or not inference_event_id.strip():
            raise ValueError("inference_event_id must be non-empty")
        inference = self.ledger.get(inference_event_id)
        if (inference.event_type not in (
                EpisodeEventType.INFERENCE, EpisodeEventType.INTERPRETATION
            ) or inference.payload.get("result_status") != "DERIVED"):
            raise ValueError("event must be a recorded derived inference")
        return self.learn(
            content,
            source=EvidenceSource.INTERNAL_INFERENCE,
            source_id=f"inference:{inference_event_id}",
            provenance_parent_event_id=inference_event_id,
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
            retrieval_tick = self.learning.cognitive_time.current_tick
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
        proof_paths = []
        for proof in result.get("proofs", []):
            path_candidate_ids = []
            for proof_fact in proof.get("facts", []):
                origin_id = proof_fact.get("source")
                candidate_id = (
                    self.learning.knowledge_event_for_origin(origin_id)
                    if isinstance(origin_id, str) else None
                )
                if candidate_id is None:
                    raise ValueError("inference proof references an unknown knowledge origin")
                if candidate_id not in path_candidate_ids:
                    path_candidate_ids.append(candidate_id)
            identity = "\\0".join((
                str(proof.get("kind")), str(proof.get("rule")),
                str(proof.get("polarity")), *path_candidate_ids,
            ))
            proof_path_id = "proof-path:" + hashlib.sha256(
                identity.encode("utf-8")
            ).hexdigest()[:24]
            proof_paths.append({
                "proof_path_id": proof_path_id,
                "kind": proof.get("kind"),
                "rule": proof.get("rule"),
                "polarity": bool(proof.get("polarity")),
                "premise_candidate_event_ids": path_candidate_ids,
            })
        initial_proof_path_assessments = (
            self.learning._proof_path_assessments(proof_paths)
        )
        knowledge_event_ids = sorted({
            event_id for origin in premise_origins
            if (event_id := self.learning.knowledge_event_for_origin(origin)) is not None
        })
        premise_assessment_statuses = []
        for premise_event_id in knowledge_event_ids:
            premise_fact_data = self.ledger.get(premise_event_id).payload.get("fact")
            if isinstance(premise_fact_data, dict):
                premise_assessment_statuses.append(
                    self.learning.evidence_assessment_for(
                        Fact(**premise_fact_data)
                    ).status
                )
        premise_evidence_status = self.learning._aggregate_proof_path_assessments(
            initial_proof_path_assessments
        )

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
                "premise_evidence_status": premise_evidence_status,
                "evidence_assessment": evidence_assessment,
                "evidence_assessment_event_id": evidence_assessment_event_id,
                "query_event_id": query_event.event_id,
                "retrieved_knowledge_event_ids": retrieved_knowledge_event_ids,
                "retrieval_event_ids": retrieval_event_ids,
                "knowledge_revision": knowledge_revision,
                "knowledge_revision_event_id": knowledge_revision_event_id,
                "question": question.strip(),
                "answer": result,
                "premise_input_event_ids": premise_origins,
                "knowledge_event_ids": knowledge_event_ids,
                "proof_paths": proof_paths,
                "proof_path_assessments": initial_proof_path_assessments,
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
        self.cognitive_time = CognitiveTime(self.ledger)
        self.learning = LearningModel(
            self.ledger, self.knowledge, individual_id=individual_id,
            cognitive_time=self.cognitive_time,
        )
        self.understanding = UnderstandingModel(
            self.ledger, self.knowledge, self.learning, individual_id=individual_id
        )

    def validate_integrity(self) -> dict:
        """Validate the complete learning, evidence, retrieval, and revision event chain."""
        events = self.ledger.events
        by_id = {event.event_id: event for event in events}
        def replay_proof_path_states(event, proof_paths):
            """Recompute path states using only the immutable ledger prefix visible at event time."""
            prefix_ledger = EpisodeLedger(origin_namespace=self.ledger.origin_namespace)
            for prior in events[:event.sequence + 1]:
                prefix_ledger.append(
                    event_id=prior.event_id,
                    event_type=prior.event_type,
                    source=prior.source,
                    payload=prior.payload,
                    parent_event_ids=prior.parent_event_ids,
                )
            prefix_system = LearningUnderstandingSystem(
                prefix_ledger, individual_id=self.individual_id
            )
            return prefix_system.learning._proof_path_assessments(proof_paths)
        revision_versions: dict[str, int] = {}
        latest_revision_ids: dict[str, str] = {}
        latest_reassessment_status: dict[str, str] = {}
        source_status_by_origin: dict[str, str] = {}
        encoded_ids: set[str] = set()
        retrieval_counts: dict[str, int] = {}
        candidate_ids = {
            event.event_id for event in events
            if event.event_type is EpisodeEventType.KNOWLEDGE_CANDIDATE
        }

        def require(event_id: str, expected: EpisodeEventType, context: str):
            if not isinstance(event_id, str) or event_id not in by_id:
                raise ValueError(f"{context}: missing event reference {event_id!r}")
            event = by_id[event_id]
            if event.event_type is not expected:
                raise ValueError(
                    f"{context}: expected {expected.value}, got {event.event_type.value}"
                )
            return event

        current_cognitive_tick = 0
        for event in events:
            payload = event.payload
            if event.event_type is EpisodeEventType.COGNITIVE_TIME_ADVANCED:
                steps = payload.get("steps")
                next_tick = payload.get("tick")
                if (event.source is not EvidenceSource.SYSTEM_ACTION
                        or event.parent_event_ids
                        or payload.get("unit") != CognitiveTime.UNIT
                        or payload.get("previous_tick") != current_cognitive_tick
                        or not isinstance(steps, int) or isinstance(steps, bool) or steps <= 0
                        or not isinstance(next_tick, int) or isinstance(next_tick, bool)
                        or next_tick != current_cognitive_tick + steps
                        or event.event_id != f"cognitive-time:{next_tick}"):
                    raise ValueError(f"{event.event_id}: invalid cognitive time transition")
                current_cognitive_tick = next_tick
            if "evidence_origin_event_ids" in payload or "external_evidence_origin_event_ids" in payload:
                self.ledger.evidence_origin_ids(event.event_id)

            if event.event_type is EpisodeEventType.SOURCE_ORIGIN:
                if (not isinstance(payload.get("source_id"), str)
                        or not payload["source_id"].strip()
                        or payload.get("individual_id") != self.individual_id):
                    raise ValueError(f"{event.event_id}: invalid source origin metadata")
                if event.source is EvidenceSource.INTERNAL_INFERENCE:
                    parents = [
                        by_id[parent_id] for parent_id in event.parent_event_ids
                    ]
                    if (len(parents) != 1
                            or parents[0].event_type not in (
                                EpisodeEventType.INFERENCE,
                                EpisodeEventType.INTERPRETATION,
                            )
                            or parents[0].payload.get("result_status") != "DERIVED"
                            or payload.get("evidence_origin_event_ids") != [parents[0].event_id]):
                        raise ValueError(f"{event.event_id}: invalid inferred source lineage")
                elif event.parent_event_ids or "evidence_origin_event_ids" in payload:
                    raise ValueError(f"{event.event_id}: unexpected source origin lineage")
                source_status_by_origin[event.event_id] = "ACTIVE"

            elif event.event_type is EpisodeEventType.SOURCE_STATUS_CHANGE:
                source_origin_id = payload.get("source_origin_event_id")
                source_origin = require(
                    source_origin_id, EpisodeEventType.SOURCE_ORIGIN, event.event_id
                )
                previous = source_status_by_origin.get(source_origin_id, "ACTIVE")
                status = payload.get("status")
                if (event.source is not EvidenceSource.INTERNAL_INFERENCE
                        or event.parent_event_ids != (source_origin_id,)
                        or source_origin.payload.get("source_id") != payload.get("source_id")
                        or source_origin.source.value != payload.get("source_kind")
                        or not isinstance(payload.get("source_id"), str)
                        or not payload["source_id"].strip()
                        or not isinstance(payload.get("reason", ""), str)
                        or payload.get("previous_status") != previous
                        or status not in ("ACTIVE", "WITHDRAWN")
                        or status == previous):
                    raise ValueError(f"{event.event_id}: invalid source status transition")
                source_status_by_origin[source_origin_id] = status

            elif event.event_type is EpisodeEventType.INPUT:
                source_origin_id = payload.get("source_origin_event_id")
                source_origin = require(
                    source_origin_id, EpisodeEventType.SOURCE_ORIGIN, event.event_id
                )
                if (source_status_by_origin.get(source_origin_id, "ACTIVE") != "ACTIVE"):
                    raise ValueError(f"{event.event_id}: input uses a withdrawn source")
                if (source_origin.payload.get("source_id") != payload.get("source_id")
                        or source_origin.source is not event.source
                        or source_origin_id not in event.parent_event_ids
                        or payload.get("evidence_origin_event_ids") != [source_origin_id]):
                    raise ValueError(f"{event.event_id}: source origin link mismatch")
                origin_input_id = payload.get("origin_input_event_id")
                if origin_input_id == event.event_id:
                    pass
                else:
                    origin_input = require(origin_input_id, EpisodeEventType.INPUT, event.event_id)
                    if (origin_input.payload.get("source_origin_event_id") != source_origin_id
                            or origin_input_id not in event.parent_event_ids
                            or origin_input.sequence >= event.sequence):
                        raise ValueError(f"{event.event_id}: duplicate input origin mismatch")
                if payload.get("individual_id") != self.individual_id:
                    raise ValueError(f"{event.event_id}: individual identity mismatch")

            elif event.event_type is EpisodeEventType.PARSED_PROPOSITION:
                require(payload.get("origin_input_event_id"), EpisodeEventType.INPUT, event.event_id)
                if not any(by_id[parent].event_type is EpisodeEventType.INPUT
                           for parent in event.parent_event_ids):
                    raise ValueError(f"{event.event_id}: missing input parent")

            elif event.event_type is EpisodeEventType.KNOWLEDGE_CANDIDATE:
                require(payload.get("origin_input_event_id"), EpisodeEventType.INPUT, event.event_id)
                if not any(by_id[parent].event_type is EpisodeEventType.PARSED_PROPOSITION
                           for parent in event.parent_event_ids):
                    raise ValueError(f"{event.event_id}: missing parsed proposition parent")
                fact = payload.get("fact")
                if not isinstance(fact, dict) or fact.get("source") != payload.get("origin_input_event_id"):
                    raise ValueError(f"{event.event_id}: fact source mismatch")

            elif event.event_type is EpisodeEventType.EVIDENCE_ASSESSMENT:
                candidate_id = payload.get("assessed_candidate_event_id")
                assessed_candidate_ids = payload.get("assessed_candidate_event_ids", [])
                if candidate_id is not None:
                    assessed_candidate_ids = [candidate_id]
                if not isinstance(assessed_candidate_ids, list):
                    raise ValueError(f"{event.event_id}: invalid assessed candidate list")
                for assessed_id in assessed_candidate_ids:
                    require(assessed_id, EpisodeEventType.KNOWLEDGE_CANDIDATE, event.event_id)
                    if assessed_id not in event.parent_event_ids:
                        raise ValueError(f"{event.event_id}: missing assessed candidate parent")
                source_change_id = payload.get("source_status_change_event_id")
                if source_change_id is not None:
                    require(source_change_id, EpisodeEventType.SOURCE_STATUS_CHANGE, event.event_id)
                    if source_change_id not in event.parent_event_ids:
                        raise ValueError(f"{event.event_id}: missing source status change parent")

            elif event.event_type is EpisodeEventType.MEMORY_ENCODING:
                candidate_id = require(
                    payload.get("memory_event_id"), EpisodeEventType.KNOWLEDGE_CANDIDATE,
                    event.event_id,
                )
                if candidate_id.event_id not in event.parent_event_ids:
                    raise ValueError(f"{event.event_id}: missing encoded candidate parent")
                cues = payload.get("cue_signature")
                if (not isinstance(cues, list) or not cues
                        or any(not isinstance(cue, str) or not cue.strip() for cue in cues)
                        or len(cues) != len(set(cues))
                        or payload.get("encoding_tick") != current_cognitive_tick):
                    raise ValueError(f"{event.event_id}: invalid memory encoding metadata")
                encoded_ids.add(candidate_id.event_id)

            elif event.event_type is EpisodeEventType.MEMORY_RETRIEVAL:
                target_id = payload.get("retrieved_event_id")
                require(target_id, EpisodeEventType.KNOWLEDGE_CANDIDATE, event.event_id)
                if target_id not in event.parent_event_ids:
                    raise ValueError(f"{event.event_id}: missing retrieved candidate parent")
                associations = payload.get("association_event_ids", [])
                if not isinstance(associations, list):
                    raise ValueError(f"{event.event_id}: invalid association event list")
                for association_id in associations:
                    require(association_id, EpisodeEventType.KNOWLEDGE_CANDIDATE, event.event_id)
                    if association_id not in event.parent_event_ids:
                        raise ValueError(f"{event.event_id}: missing association parent")
                retrieval_counts[target_id] = retrieval_counts.get(target_id, 0) + 1
                retrieval_mode = payload.get("retrieval_mode")
                if retrieval_mode == "DIRECT":
                    retrieval_trace = payload.get("cue_signature")
                elif retrieval_mode == "ASSOCIATIVE":
                    retrieval_trace = payload.get("cue_path")
                else:
                    retrieval_trace = None
                if (payload.get("retrieval_count") != retrieval_counts[target_id]
                        or not isinstance(payload.get("tick"), int)
                        or isinstance(payload.get("tick"), bool)
                        or payload.get("tick") != current_cognitive_tick
                        or not isinstance(retrieval_trace, list)
                        or not retrieval_trace
                        or any(not isinstance(cue, str) or not cue.strip()
                               for cue in retrieval_trace)
                        or len(retrieval_trace) != len(set(retrieval_trace))):
                    raise ValueError(f"{event.event_id}: invalid retrieval sequence")

            elif event.event_type is EpisodeEventType.REASSESSMENT:
                inference_id = payload.get("inference_event_id")
                if not isinstance(inference_id, str) or inference_id not in by_id:
                    raise ValueError(f"{event.event_id}: missing reassessed inference")
                inference = by_id[inference_id]
                if (inference.event_type not in (
                        EpisodeEventType.INFERENCE, EpisodeEventType.INTERPRETATION
                    ) or inference.payload.get("result_status") != "DERIVED"
                        or inference_id not in event.parent_event_ids):
                    raise ValueError(f"{event.event_id}: invalid reassessed inference")
                premise_ids = payload.get("premise_candidate_event_ids")
                assessment_ids = payload.get("assessment_event_ids")
                if not isinstance(premise_ids, list) or not premise_ids:
                    raise ValueError(f"{event.event_id}: missing premise candidates")
                if not isinstance(assessment_ids, list):
                    raise ValueError(f"{event.event_id}: invalid assessment references")
                for candidate_id in premise_ids:
                    require(candidate_id, EpisodeEventType.KNOWLEDGE_CANDIDATE, event.event_id)
                    if candidate_id not in event.parent_event_ids:
                        raise ValueError(f"{event.event_id}: missing premise candidate parent")
                for assessment_id in assessment_ids:
                    require(assessment_id, EpisodeEventType.EVIDENCE_ASSESSMENT, event.event_id)
                    if assessment_id not in event.parent_event_ids:
                        raise ValueError(f"{event.event_id}: missing premise assessment parent")
                proof_path_rows = payload.get("proof_path_assessments", [])
                if not isinstance(proof_path_rows, list):
                    raise ValueError(f"{event.event_id}: invalid proof path assessments")
                known_paths = {
                    row.get("proof_path_id"): row
                    for row in inference.payload.get("proof_paths", [])
                    if isinstance(row, dict)
                }
                for row in proof_path_rows:
                    if (not isinstance(row, dict)
                            or row.get("proof_path_id") not in known_paths
                            or row.get("status") not in {
                                "SUPPORTED", "CONFLICTED", "INVALIDATED", "UNVERIFIED"
                            }
                            or not isinstance(row.get("polarity"), bool)
                            or row.get("polarity") is not known_paths[row.get("proof_path_id")].get("polarity")):
                        raise ValueError(f"{event.event_id}: invalid proof path state")
                    path_candidates = row.get("premise_candidate_event_ids")
                    if (path_candidates != known_paths[row["proof_path_id"]].get("premise_candidate_event_ids")
                            or any(candidate_id not in premise_ids for candidate_id in path_candidates)):
                        raise ValueError(f"{event.event_id}: proof path premise mismatch")
                replayed_rows = replay_proof_path_states(
                    event, inference.payload.get("proof_paths", [])
                )
                if proof_path_rows != replayed_rows:
                    raise ValueError(f"{event.event_id}: historical proof path replay mismatch")
                dependency_ids = payload.get("dependency_inference_event_ids", [])
                dependency_reassessment_ids = payload.get("dependency_reassessment_event_ids", [])
                if not isinstance(dependency_ids, list) or not isinstance(dependency_reassessment_ids, list):
                    raise ValueError(f"{event.event_id}: invalid dependency references")
                for dependency_id in dependency_ids:
                    if dependency_id not in by_id:
                        raise ValueError(f"{event.event_id}: missing dependency inference")
                    dependency = by_id[dependency_id]
                    if (dependency.event_type not in (
                            EpisodeEventType.INFERENCE, EpisodeEventType.INTERPRETATION
                        ) or dependency.sequence >= event.sequence
                            or dependency_id not in event.parent_event_ids):
                        raise ValueError(f"{event.event_id}: invalid dependency inference parent")
                for dependency_reassessment_id in dependency_reassessment_ids:
                    dependency_reassessment = require(
                        dependency_reassessment_id, EpisodeEventType.REASSESSMENT, event.event_id
                    )
                    if (dependency_reassessment.sequence >= event.sequence
                            or dependency_reassessment_id not in event.parent_event_ids
                            or dependency_reassessment.payload.get("inference_event_id")
                                not in dependency_ids):
                        raise ValueError(f"{event.event_id}: invalid dependency reassessment parent")
                premise_assessments = payload.get("premise_assessments")
                if not isinstance(premise_assessments, list) or not premise_assessments:
                    raise ValueError(f"{event.event_id}: missing premise assessments")
                statuses = [row.get("status") for row in premise_assessments
                            if isinstance(row, dict)]
                if len(statuses) != len(premise_assessments) or any(
                    status not in {item.value for item in EvidenceStatus}
                    for status in statuses
                ):
                    raise ValueError(f"{event.event_id}: invalid premise assessment status")
                if proof_path_rows:
                    expected_status = self.learning._aggregate_proof_path_assessments(
                        proof_path_rows
                    )
                elif any(status == EvidenceStatus.CONFLICTED.value for status in statuses):
                    expected_status = "CONFLICTED"
                elif any(status == EvidenceStatus.REFUTED.value for status in statuses):
                    expected_status = "INVALIDATED"
                elif statuses and all(
                    status == EvidenceStatus.SUPPORTED.value for status in statuses
                ):
                    expected_status = "SUPPORTED"
                else:
                    expected_status = "UNVERIFIED"
                if payload.get("current_status") != expected_status:
                    raise ValueError(f"{event.event_id}: reassessment status mismatch")
                previous_status = latest_reassessment_status.get(
                    inference_id,
                    inference.payload.get("premise_evidence_status", "UNVERIFIED"),
                )
                if payload.get("previous_status") != previous_status:
                    raise ValueError(f"{event.event_id}: broken reassessment sequence")
                latest_reassessment_status[inference_id] = expected_status

            elif event.event_type is EpisodeEventType.KNOWLEDGE_REVISION:
                claim_id = payload.get("claim_id")
                version = payload.get("revision_number")
                if not isinstance(claim_id, str) or not isinstance(version, int) or isinstance(version, bool):
                    raise ValueError(f"{event.event_id}: invalid revision identity")
                expected_version = revision_versions.get(claim_id, 0) + 1
                previous_id = latest_revision_ids.get(claim_id)
                if (version != expected_version
                        or payload.get("previous_revision_event_id") != previous_id):
                    raise ValueError(f"{event.event_id}: broken revision sequence")
                assessment_id = require(
                    payload.get("assessment_event_id"), EpisodeEventType.EVIDENCE_ASSESSMENT,
                    event.event_id,
                )
                if (assessment_id.event_id not in event.parent_event_ids
                        or assessment_id.payload.get("claim_id") != claim_id
                        or assessment_id.payload.get("status") != payload.get("state_status")):
                    raise ValueError(f"{event.event_id}: revision assessment mismatch")
                if previous_id is not None:
                    require(previous_id, EpisodeEventType.KNOWLEDGE_REVISION, event.event_id)
                    if previous_id not in event.parent_event_ids:
                        raise ValueError(f"{event.event_id}: missing previous revision parent")
                candidates = payload.get("candidate_event_ids")
                if not isinstance(candidates, list) or not candidates:
                    raise ValueError(f"{event.event_id}: revision has no candidate events")
                for candidate_id in candidates:
                    require(candidate_id, EpisodeEventType.KNOWLEDGE_CANDIDATE, event.event_id)
                revision_versions[claim_id] = version
                latest_revision_ids[claim_id] = event.event_id

            elif event.event_type in (
                EpisodeEventType.INFERENCE, EpisodeEventType.INTERPRETATION
            ) and "answer" in payload:
                query_id = require(
                    payload.get("query_event_id"), EpisodeEventType.UNDERSTANDING_QUERY,
                    event.event_id,
                )
                if query_id.event_id not in event.parent_event_ids:
                    raise ValueError(f"{event.event_id}: missing query parent")
                for field in ("knowledge_event_ids", "retrieval_event_ids"):
                    values = payload.get(field, [])
                    if not isinstance(values, list):
                        raise ValueError(f"{event.event_id}: invalid {field}")
                    for referenced_id in values:
                        expected = (
                            EpisodeEventType.KNOWLEDGE_CANDIDATE
                            if field == "knowledge_event_ids"
                            else EpisodeEventType.MEMORY_RETRIEVAL
                        )
                        require(referenced_id, expected, event.event_id)
                        if referenced_id not in event.parent_event_ids:
                            raise ValueError(f"{event.event_id}: missing {field} parent")
                proof_paths = payload.get("proof_paths", [])
                proof_path_assessments = payload.get("proof_path_assessments", [])
                if not isinstance(proof_paths, list) or not isinstance(proof_path_assessments, list):
                    raise ValueError(f"{event.event_id}: invalid proof path records")
                path_ids = set()
                for path in proof_paths:
                    if (not isinstance(path, dict)
                            or not isinstance(path.get("proof_path_id"), str)
                            or path["proof_path_id"] in path_ids
                            or path.get("kind") not in {"DIRECT", "DERIVED"}
                            or (path.get("rule") is not None and not isinstance(path.get("rule"), str))
                            or not isinstance(path.get("premise_candidate_event_ids"), list)
                            or not path["premise_candidate_event_ids"]
                            or not isinstance(path.get("polarity"), bool)):
                        raise ValueError(f"{event.event_id}: malformed proof path")
                    if len(path["premise_candidate_event_ids"]) != len(set(path["premise_candidate_event_ids"])):
                        raise ValueError(f"{event.event_id}: duplicate proof path premise")
                    expected_identity = "\\0".join((
                        str(path.get("kind")), str(path.get("rule")),
                        str(path.get("polarity")), *path["premise_candidate_event_ids"],
                    ))
                    expected_path_id = "proof-path:" + hashlib.sha256(
                        expected_identity.encode("utf-8")
                    ).hexdigest()[:24]
                    if path["proof_path_id"] != expected_path_id:
                        raise ValueError(f"{event.event_id}: proof path identity mismatch")
                    path_ids.add(path["proof_path_id"])
                    for candidate_id in path["premise_candidate_event_ids"]:
                        require(candidate_id, EpisodeEventType.KNOWLEDGE_CANDIDATE, event.event_id)
                        if candidate_id not in event.payload.get("knowledge_event_ids", []):
                            raise ValueError(f"{event.event_id}: proof path candidate missing from inference")
                        if candidate_id not in event.parent_event_ids:
                            raise ValueError(f"{event.event_id}: missing proof path candidate parent")
                assessment_path_ids = set()
                for row in proof_path_assessments:
                    if (not isinstance(row, dict)
                            or row.get("proof_path_id") not in path_ids
                            or row.get("status") not in {
                                "SUPPORTED", "CONFLICTED", "INVALIDATED", "UNVERIFIED"
                            }
                            or not isinstance(row.get("polarity"), bool)
                            or not isinstance(row.get("premise_candidate_event_ids"), list)):
                        raise ValueError(f"{event.event_id}: malformed proof path assessment")
                    path_id = row["proof_path_id"]
                    path = next(item for item in proof_paths if item["proof_path_id"] == path_id)
                    if (row["premise_candidate_event_ids"] != path["premise_candidate_event_ids"]
                            or row["polarity"] is not path["polarity"]):
                        raise ValueError(f"{event.event_id}: proof path assessment mismatch")
                    assessment_path_ids.add(path_id)
                if assessment_path_ids != path_ids:
                    raise ValueError(f"{event.event_id}: proof path assessment index mismatch")
                if proof_path_assessments and payload.get("premise_evidence_status") != (
                    self.learning._aggregate_proof_path_assessments(proof_path_assessments)
                ):
                    raise ValueError(f"{event.event_id}: initial proof path aggregate mismatch")
                replayed_rows = replay_proof_path_states(event, proof_paths)
                if proof_path_assessments != replayed_rows:
                    raise ValueError(f"{event.event_id}: historical proof path replay mismatch")
                revision_id = payload.get("knowledge_revision_event_id")
                if revision_id is not None:
                    require(revision_id, EpisodeEventType.KNOWLEDGE_REVISION, event.event_id)
                    if revision_id not in event.parent_event_ids:
                        raise ValueError(f"{event.event_id}: missing knowledge revision parent")

        memory_trace_ids = {trace.event_id for trace in self.learning.memory_accessibility.traces}
        if memory_trace_ids != encoded_ids:
            raise ValueError("memory trace index does not match MEMORY_ENCODING events")
        for event_id, trace in (
            (trace.event_id, trace) for trace in self.learning.memory_accessibility.traces
        ):
            if trace.retrieval_count != retrieval_counts.get(event_id, 0):
                raise ValueError(f"{event_id}: retrieval count does not match ledger history")
        if len(self.knowledge.facts) != sum(
            1 for event in events
            if event.event_type is EpisodeEventType.KNOWLEDGE_CANDIDATE
            and event.payload.get("added_to_knowledge") is True
        ):
            raise ValueError("FactMemory view does not match added knowledge candidates")

        return {
            "valid": True,
            "individual_id": self.individual_id,
            "event_count": len(events),
            "source_origin_count": sum(e.event_type is EpisodeEventType.SOURCE_ORIGIN for e in events),
            "input_count": sum(e.event_type is EpisodeEventType.INPUT for e in events),
            "knowledge_candidate_count": len(candidate_ids),
            "memory_encoding_count": len(encoded_ids),
            "memory_retrieval_count": sum(retrieval_counts.values()),
            "knowledge_revision_count": sum(
                e.event_type is EpisodeEventType.KNOWLEDGE_REVISION for e in events
            ),
        }

    def to_json(self) -> str:
        return self.ledger.to_json()

    @classmethod
    def from_json(cls, content: str, *, individual_id: str = "individual-1") -> "LearningUnderstandingSystem":
        system = cls(EpisodeLedger.from_json(content), individual_id=individual_id)
        system.validate_integrity()
        return system