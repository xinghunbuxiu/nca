"""Unified acquisition entry point plus independently grounded event memory."""
from __future__ import annotations

from typing import Mapping

from nca.event_grounding import (
    EventGrounding, EventGroundingArchive, LanguageObservation,
)
from nca.event_experience import (
    EventConceptAdjudication, EventConceptLearner, EventExperienceArchive,
    EventFeatureEvidence, EventInstance,
)
from nca.grounded_construction_learning import GroundedConstructionLearner
from nca.lexical_grounding_learning import LexicalGroundingLearner
from nca.lexical_substitution_learning import LexicalSubstitutionLearner
from nca.compositional_feature_learning import CompositionalFeatureLearner
from nca.frame_contrast_learner import FrameContrastLearner
from nca.induced_construction_frames import UnsupervisedFrameInducer
from nca.language_acquisition import RawToFunctionalAcquisition


class LanguageUnderstandingAcquisition:
    """Acquire structural hypotheses and retain externally grounded event links.

    Structural discovery and event grounding are separate: learned patterns may
    never create event identity or certify their own semantic interpretation.
    """

    def __init__(self, **lexical_options) -> None:
        self.lexical = RawToFunctionalAcquisition(**lexical_options)
        self.frames = UnsupervisedFrameInducer()
        self.contrasts = FrameContrastLearner()
        self.event_archive = EventGroundingArchive()
        self.event_experience = EventExperienceArchive()
        self.event_concepts = EventConceptLearner(self.event_experience)
        self.grounded_constructions = GroundedConstructionLearner(
            self.event_archive, self.event_experience,
        )
        self.lexical_grounding = LexicalGroundingLearner(
            self.event_archive, self.event_experience,
        )
        self.lexical_substitution = LexicalSubstitutionLearner(
            self.event_archive, self.event_experience,
        )
        self.compositional_features = CompositionalFeatureLearner(
            self.event_archive, self.event_experience,
        )
        self._fitted = False
        self._report: dict | None = None

    def record_observation(self, observation_id: str, raw_text: str,
                           source_id: str | None = None) -> bool:
        """Archive raw input immediately, even when no structural analysis succeeds."""
        return self.event_archive.add_observation(LanguageObservation(
            observation_id, raw_text, source_id or observation_id,
        ))

    def ground_observation(self, grounding_id: str, observation_id: str,
                           event_id: str, evidence_kind: str,
                           evidence_source_id: str, evidence_note: str = "") -> bool:
        """Attach event identity only when independently supported."""
        return self.event_archive.add_grounding(EventGrounding(
            grounding_id, observation_id, event_id, evidence_kind,
            evidence_source_id, evidence_note,
        ))

    def compare_grounded_expressions(self, first_observation_id: str,
                                     second_observation_id: str) -> dict:
        return self.event_archive.compare(first_observation_id, second_observation_id)

    def record_event_instance(self, event_id: str, source_id: str) -> bool:
        return self.event_experience.add_event(EventInstance(event_id, source_id))

    def record_event_feature(self, evidence_id: str, event_id: str,
                             feature_key: str, feature_value: str,
                             evidence_kind: str, evidence_source_id: str,
                             note: str = "") -> bool:
        return self.event_experience.add_feature(EventFeatureEvidence(
            evidence_id, event_id, feature_key, feature_value,
            evidence_kind, evidence_source_id, note,
        ))

    def adjudicate_event_concept(self, adjudication_id: str, event_id: str,
                                 concept_id: str, evidence_kind: str,
                                 evidence_source_id: str, note: str = "") -> bool:
        return self.event_experience.adjudicate(EventConceptAdjudication(
            adjudication_id, event_id, concept_id, evidence_kind,
            evidence_source_id, note,
        ))

    def learn_event_concepts(self) -> dict:
        return self.event_concepts.fit()

    def analyze_event_instance(self, event_id: str, concept_id: str) -> dict:
        return self.event_concepts.analyze_instance(event_id, concept_id)

    def learn_grounded_constructions(self) -> dict:
        if not self._fitted or self._report is None:
            raise ValueError("fit must be called before learning grounded constructions")
        return self.grounded_constructions.fit(
            self._report["stages"]["ordered_construction_frames"],
        )

    def learn_lexical_grounding(self) -> dict:
        if not self._fitted or self._report is None:
            raise ValueError("fit must be called before learning lexical grounding")
        frame_report = self._report["stages"]["ordered_construction_frames"]
        report = self.lexical_grounding.fit(frame_report)
        report["substitution_learning"] = self.lexical_substitution.fit(frame_report)
        return report


    def evaluate_lexical_transfer(self) -> dict:
        """Evaluate learned lexical-feature associations on held-out events."""
        if not self._fitted or self._report is None:
            raise ValueError("fit must be called before evaluating lexical transfer")
        return self.lexical_substitution.evaluate_leave_one_event_out(
            self._report["stages"]["ordered_construction_frames"],
        )

    def evaluate_compositional_transfer(self) -> dict:
        """Evaluate component-composed feature predictions on held-out events."""
        if not self._fitted or self._report is None:
            raise ValueError("fit must be called before evaluating compositional transfer")
        return self.compositional_features.evaluate_leave_one_event_out(
            self._report["stages"]["ordered_construction_frames"],
        )

    def fit(self, observations: Mapping[str, str]) -> dict:
        for observation_id, raw_text in observations.items():
            self.record_observation(observation_id, raw_text, observation_id)
        lexical_report = self.lexical.fit(observations)
        surfaces = self.lexical.candidate_surfaces()
        if len(surfaces) >= 3:
            frame_report = self.frames.fit(observations, surfaces)
            contrast_report = self.contrasts.fit(frame_report)
        else:
            frame_report = {
                "observation_count": len(observations),
                "candidate_surface_count": len(surfaces),
                "ordered_trace_count": 0,
                "induced_frame_count": 0,
                "frames": [],
                "status": "INSUFFICIENT_CANDIDATE_SURFACES",
            }
            contrast_report = {
                "source_frame_count": 0, "normalized_ordered_pair_count": 0,
                "order_reversal_count": 0, "gap_variation_count": 0,
                "contrasts": [], "status": "INSUFFICIENT_FRAME_EVIDENCE",
            }
        self._fitted = True
        self._report = {
            "status": "EXPERIENCE_GROUNDED_ACQUISITION_HYPOTHESES",
            "stages": {
                "lexical_and_functional": lexical_report,
                "ordered_construction_frames": frame_report,
                "frame_contrasts": contrast_report,
                "event_grounding": {
                    "archived_observation_count": len(self.event_archive.observations),
                    "independent_grounding_count": len(self.event_archive.groundings),
                    "event_identity_inferred_from_text": False,
                },
                "event_experience": {
                    "event_instance_count": len(self.event_experience.events),
                    "feature_evidence_count": len(self.event_experience.features),
                    "concept_adjudication_count": len(self.event_experience.adjudications),
                    "concept_abstraction_requires_independent_labels": True,
                },
            },
            "capability_boundary": {
                "automatic_candidate_discovery": True,
                "pos_tags_assigned": False,
                "subject_object_roles_assigned": False,
                "semantic_roles_assigned": False,
                "negation_scope_understood": False,
                "degree_scope_understood": False,
                "truth_conditional_composition": False,
                "open_domain_dialogue": False,
                "event_grounding_requires_independent_evidence": True,
            },
        }
        return self._report

    def analyze_unseen(self, observation_id: str, raw_text: str,
                       additional_candidate_surfaces: tuple[str, ...] = ()) -> dict:
        if not self._fitted:
            raise ValueError("fit must be called before analyze_unseen")
        self.record_observation(observation_id, raw_text, observation_id)
        surfaces = tuple(dict.fromkeys(
            self.lexical.candidate_surfaces() + tuple(additional_candidate_surfaces)
        ))
        if len(surfaces) < 3:
            return {
                "observation_id": observation_id, "raw_text": raw_text,
                "status": "INSUFFICIENT_CANDIDATES", "matching_frames": [],
            }
        return self.frames.analyze(observation_id, raw_text, surfaces)
