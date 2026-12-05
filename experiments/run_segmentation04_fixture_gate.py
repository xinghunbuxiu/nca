"""SEGMENTATION-04 validation fixture integrity and aggregate evaluator sanity."""
from nca.segmentation04_fixture import (
    HiddenSegmentation04Evaluator, generate_segmentation04_validation_fixture,
    public_payload,
)


def main():
    fixture = generate_segmentation04_validation_fixture()
    payload = public_payload(fixture)
    # Deliberately conservative baseline: abstain on every case.
    predictions = [{"case_id": row["case_id"], "selected_spans": None}
                   for row in payload["cases"]]
    result = HiddenSegmentation04Evaluator(fixture._hidden_cases).evaluate(predictions)
    assert result["correct_abstentions_on_incomplete_cases"] == 1
    assert result["abstained_on_complete_cases"] == 4
    print({
        "experiment": "SEGMENTATION-04-VALIDATION-FIXTURE-GATE-01",
        "public_case_count": len(payload["cases"]),
        "public_fields": ["case_id", "context_id", "text", "candidate occurrences and evidence"],
        "baseline": "ABSTAIN_ALL",
        "aggregate_evaluation": result,
        "hidden_labels_in_public_payload": False,
        "final_heldout_accessed": False,
        "autonomous_learning_claim": False,
    })


if __name__ == "__main__":
    main()
