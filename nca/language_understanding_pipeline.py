"""One entry point joining raw lexical, functional, frame, and contrast acquisition."""
from __future__ import annotations

from typing import Mapping

from nca.frame_contrast_learner import FrameContrastLearner
from nca.induced_construction_frames import UnsupervisedFrameInducer
from nca.language_acquisition import RawToFunctionalAcquisition


class LanguageUnderstandingAcquisition:
    """Run current acquisition stages over raw text, without a supplied lexicon.

    Outputs are auditable hypotheses, not a natural-language parser.
    """

    def __init__(self, **lexical_options) -> None:
        self.lexical = RawToFunctionalAcquisition(**lexical_options)
        self.frames = UnsupervisedFrameInducer()
        self.contrasts = FrameContrastLearner()
        self._fitted = False
        self._report: dict | None = None

    def fit(self, observations: Mapping[str, str]) -> dict:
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
            },
        }
        return self._report

    def analyze_unseen(self, observation_id: str, raw_text: str,
                       additional_candidate_surfaces: tuple[str, ...] = ()) -> dict:
        if not self._fitted:
            raise ValueError("fit must be called before analyze_unseen")
        surfaces = tuple(dict.fromkeys(
            self.lexical.candidate_surfaces() + tuple(additional_candidate_surfaces)
        ))
        if len(surfaces) < 3:
            return {
                "observation_id": observation_id, "raw_text": raw_text,
                "status": "INSUFFICIENT_CANDIDATES", "matching_frames": [],
            }
        return self.frames.analyze(observation_id, raw_text, surfaces)
