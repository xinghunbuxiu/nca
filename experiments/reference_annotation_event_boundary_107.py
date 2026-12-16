"""Prototype 107: test an independent reference annotation event."""
from __future__ import annotations
import json
from nca.cognitive_session import CognitiveInteractionSession
from nca.concept_formation import ConceptAssignment, PerceptualObservation
from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.learning_understanding import LearningUnderstandingSystem
from nca.referential_interpretation import ReferenceAttempt
from nca.symbol_grounding import GroundingExposure

def run_experiment() -> dict:
    ledger = EpisodeLedger(origin_namespace="prototype-107")
    interaction = CognitiveInteractionSession(ledger=ledger)
    interaction.record_perception(
        PerceptualObservation("cup-observation", 1, ("round", "handle"), (1.0, 2.0)),
        ConceptAssignment("cup-observation", "CREATED", "temporary-cup", ()),
    )
    for index, context in enumerate(("kitchen", "table", "market"), start=1):
        interaction.receive_symbol(GroundingExposure(
            f"cup-exposure-{index}", "cup-signal", ("temporary-cup",), context
        ))
    resolution, reference_event = interaction.interpret_reference(ReferenceAttempt(
        "cup-reference", "cup-signal", ("temporary-cup",), "scene-A"
    ))
    learning = LearningUnderstandingSystem(ledger, individual_id="individual-1")
    receipt = learning.learning.learn("杯子位于厨房", source_id="text-source-1")
    parse_event = ledger.get(receipt.parse_event_id)
    fact_before = dict(parse_event.payload["parsed_fact"])
    annotation = ledger.append(
        event_id="reference-annotation:cup-reference",
        event_type=EpisodeEventType.INTERPRETATION,
        source=EvidenceSource.INTERNAL_INFERENCE,
        payload={
            "interpretation_kind": "REFERENCE_ANNOTATION",
            "status": resolution.status,
            "raw_subject": fact_before["subject"],
            "reference_attempt_event_id": reference_event.event_id,
            "signal_signature": resolution.signal_signature,
            "context_signature": resolution.context_signature,
            "resolved_concept_id": resolution.concept_id,
            "candidate_concept_ids": list(resolution.candidate_concept_ids),
            "certainty": "PROVISIONAL" if resolution.concept_id else "UNRESOLVED",
            "proposition_truth_effect": "NONE",
        },
        parent_event_ids=(parse_event.event_id, reference_event.event_id),
    )
    return {
        "resolution_status": resolution.status,
        "annotation_event_id": annotation.event_id,
        "annotation_parent_event_ids": list(annotation.parent_event_ids),
        "parsed_fact_before": fact_before,
        "parsed_fact_after": ledger.get(receipt.parse_event_id).payload["parsed_fact"],
        "annotation_evidence_origins": list(ledger.evidence_origin_ids(annotation.event_id)),
        "text_input_evidence_origins": list(ledger.evidence_origin_ids(receipt.input_event_id)),
        "reference_evidence_origins": list(ledger.evidence_origin_ids(reference_event.event_id)),
        "integrity": learning.validate_integrity(),
    }

if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True))
