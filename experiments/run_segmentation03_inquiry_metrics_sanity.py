"""Metric sanity experiment; synthetic examples only, not S0/S1/S2 results."""
from nca.segmentation03_inquiry_metrics import score_inquiry_cases


def main():
    # Same underlying binary uncertainty and same correct resolution. The
    # S2-style four-option answer has higher answer capacity; this runner
    # deliberately does not treat that capacity as measured information gain.
    common = {
        "prior": {"a": 0.5, "b": 0.5},
        "posterior": {"a": 1.0, "b": 0.0},
        "predicted": "a", "gold": ["a"], "inquiry_count": 1,
    }
    s1 = score_inquiry_cases([{**common, "answer_option_count": 2}])
    s2 = score_inquiry_cases([{**common, "answer_option_count": 4}])
    assert s1["accuracy_all_cases"] == s2["accuracy_all_cases"] == 1.0
    assert s1["mean_uncertainty_reduction_bits"] == s2["mean_uncertainty_reduction_bits"] == 1.0
    assert s1["mean_answer_capacity_bits"] == 1.0
    assert s2["mean_answer_capacity_bits"] == 2.0
    print({
        "experiment": "SEGMENTATION-03-INQUIRY-METRICS-SANITY-01",
        "synthetic_only": True,
        "s1": s1,
        "s2": s2,
        "conclusion": "answer capacity and posterior information gain are reported separately",
        "real_learner_evaluated": False,
        "final_heldout_accessed": False,
    })


if __name__ == "__main__":
    main()
