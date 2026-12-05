"""SEGMENTATION-04 validation fixture and isolated evaluator gate."""
from nca.segmentation04_fixture import generate_segmentation04_validation_fixture, public_payload
from nca.segmentation04_process import evaluate_segmentation04_predictions


def main():
    fixture = generate_segmentation04_validation_fixture()
    payload = public_payload(fixture)
    predictions = [{"case_id": row["case_id"], "selected_spans": None}
                   for row in payload["cases"]]
    result = evaluate_segmentation04_predictions(fixture, predictions)
    assert result["correct_abstentions_on_incomplete_cases"] == 1
    assert result["abstained_on_complete_cases"] == 4
    print({
        "experiment": "SEGMENTATION-04-VALIDATION-FIXTURE-GATE-01",
        "public_case_count": len(payload["cases"]),
        "baseline": "ABSTAIN_ALL",
        "aggregate_evaluation": result,
        "public_payload_has_hidden_labels": False,
        "evaluator_process_separated": True,
        "os_sandbox_claim": False,
        "final_heldout_accessed": False,
        "autonomous_learning_claim": False,
    })


if __name__ == "__main__":
    main()
