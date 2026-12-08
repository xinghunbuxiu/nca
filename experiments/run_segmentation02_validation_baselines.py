"""Compare frozen historical heuristics on SEGMENTATION-02 validation only."""
from __future__ import annotations
import json
from nca.segmentation02_fixture import generate_segmentation02_fixture
from nca.segmentation02_process import evaluate_segmentation02_in_isolated_process
from nca.segmentation02_baselines import (
    empty_predictions, frequency_predictions, fixed_length_predictions,
    longest_match_predictions,
)
from nca.segmentation01_candidate_discovery import discover_expression_candidates


def main():
    fixture=generate_segmentation02_fixture(20261206)
    train,validation=fixture.training,fixture.validation
    frozen_candidate01=discover_expression_candidates(
        train,validation,min_length=1,max_length=5,min_occurrences=3,
        min_distinct_observations=2,min_left_context_diversity=2,
        min_right_context_diversity=2,max_candidates=64,
    )
    methods={
        "empty":empty_predictions(validation),
        "frequency_min4_obs2":frequency_predictions(train,validation,4,2),
        "fixed_length_2":fixed_length_predictions(validation,2),
        "longest_match_min3_obs2":longest_match_predictions(train,validation,3,2),
        "segmentation01_candidate01_frozen_parameters":frozen_candidate01.predictions,
    }
    results={}
    for name,predictions in methods.items():
        results[name]=evaluate_segmentation02_in_isolated_process(
            fixture,"validation",predictions,{})
    report={
        "experiment":"NCA-3.0-SEGMENTATION-02-VALIDATION-BASELINES-01",
        "classification":"validation_only_baseline_comparison; no_new_learner",
        "seed":20261206,
        "parameters_frozen":{
            "frequency":{"min_occurrences":4,"min_observations":2,"max_length":5},
            "fixed_length":{"length":2},
            "longest_match":{"min_occurrences":3,"min_observations":2,"max_length":5},
            "candidate01":{"min_length":1,"max_length":5,"min_occurrences":3,
                "min_distinct_observations":2,"min_left_context_diversity":2,
                "min_right_context_diversity":2,"max_candidates":64},
        },
        "candidate01_surfaces":[c.surface for c in frozen_candidate01.candidates],
        "results":results,
        "final_heldout_status":"SEALED_NOT_EVALUATED",
        "limitations":[
            "All results are on the validation split only; no final-heldout evaluation.",
            "Baselines are substring heuristics, not a semantic learner.",
            "No lexical grounding or natural Chinese segmentation claim.",
        ],
    }
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
