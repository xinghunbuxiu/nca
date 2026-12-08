"""Inspect candidate evidence on train/validation without reading hidden labels."""
from __future__ import annotations
import json
from nca.segmentation01_candidate_discovery import discover_expression_candidates
from nca.segmentation02_fixture import generate_segmentation02_fixture


def main():
    fixture=generate_segmentation02_fixture(20261206)
    result=discover_expression_candidates(
        fixture.training,fixture.validation,min_length=1,max_length=5,
        min_occurrences=3,min_distinct_observations=2,
        min_left_context_diversity=2,min_right_context_diversity=2,
        max_candidates=64,
    )
    details=[]
    for candidate in result.candidates:
        containing=[other.surface for other in result.candidates
                    if len(other.surface)>len(candidate.surface)
                    and candidate.surface in other.surface]
        occurrences=[]
        for row in fixture.validation.observations:
            start=0
            while True:
                pos=row.text.find(candidate.surface,start)
                if pos<0: break
                occurrences.append({
                    "observation_id":row.observation_id,
                    "start":pos,"end":pos+len(candidate.surface),
                    "at_text_start":pos==0,
                    "at_text_end":pos+len(candidate.surface)==len(row.text),
                })
                start=pos+1
        details.append({
            "surface":candidate.surface,
            "length":len(candidate.surface),
            "occurrence_count_train":candidate.occurrence_count,
            "distinct_observations_train":candidate.distinct_observation_count,
            "left_context_diversity":candidate.left_context_diversity,
            "right_context_diversity":candidate.right_context_diversity,
            "left_context_entropy":candidate.left_context_entropy,
            "right_context_entropy":candidate.right_context_entropy,
            "score":candidate.score,
            "contained_in_candidates":containing,
            "validation_occurrence_count":len(occurrences),
            "validation_occurrences":occurrences,
        })
    report={
        "experiment":"NCA-3.0-SEGMENTATION-02-CANDIDATE-EVIDENCE-DIAGNOSTICS-01",
        "classification":"public-text-only-candidate-evidence-inspection; no-hidden-label-access",
        "candidate_details":details,
        "final_heldout_status":"SEALED_NOT_EVALUATED",
        "limitations":[
            "Diagnostic reports candidate statistics and raw-text occurrence locations only.",
            "It does not inspect validation or final-heldout gold spans.",
            "No learning or semantic understanding claim.",
        ],
    }
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
