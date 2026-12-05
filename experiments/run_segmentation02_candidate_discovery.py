"""Validation-only sweep for SEGMENTATION-02 candidate projection/abstention."""
from __future__ import annotations
import json
from nca.segmentation02_fixture import generate_segmentation02_fixture
from nca.segmentation02_candidate_discovery import discover_segmentation02_candidates
from nca.segmentation02_process import evaluate_segmentation02_in_isolated_process


def main():
    fixture=generate_segmentation02_fixture(20261206)
    trials=[]
    for min_spans in (0,1,2,3,4):
        result=discover_segmentation02_candidates(
            fixture.training,fixture.validation,
            min_occurrences=3,min_distinct_observations=2,
            min_left_context_diversity=2,min_right_context_diversity=2,
            max_candidates=64,length_bonus=0.25,
            min_supported_spans_for_abstention=min_spans,
        )
        metrics=evaluate_segmentation02_in_isolated_process(
            fixture,"validation",result.predictions,result.abstentions)
        trials.append({
            "min_supported_spans_for_abstention":min_spans,
            "candidate_count":len(result.candidates),
            "predicted_span_count":sum(len(v) for v in result.predictions.values()),
            "abstained_case_count":sum(result.abstentions.values()),
            "abstention_reasons":dict(result.abstention_reasons),
            "metrics":metrics,
        })
    report={
        "experiment":"NCA-3.0-SEGMENTATION-02-CANDIDATE-DISCOVERY-01",
        "classification":"validation_only_candidate_projection_and_abstention_hypothesis; not_semantic_learning",
        "seed":20261206,
        "frozen_candidate_induction_parameters":{
            "min_occurrences":3,"min_distinct_observations":2,
            "min_left_context_diversity":2,"min_right_context_diversity":2,
            "max_candidates":64,"length_bonus":0.25,
        },
        "validation_threshold_trials":trials,
        "final_heldout_status":"SEALED_NOT_EVALUATED",
        "limitations":[
            "Only training raw text induces candidates; validation raw text is used for prediction and aggregate evaluation.",
            "The abstention rule is a heuristic based on selected multi-codepoint spans, not a learned uncertainty model.",
            "Synthetic validation split only; no natural Chinese segmentation or semantic understanding claim.",
            "Final-heldout remains sealed and was not evaluated.",
        ],
    }
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
