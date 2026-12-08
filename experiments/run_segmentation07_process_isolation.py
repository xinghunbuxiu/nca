"""SEGMENTATION-07 synthetic calibration/target process-boundary experiment."""
import json
from nca.segmentation07_process import run_calibration_target_separation


def main():
    calibration = [
        {"record_id": "cal-a1", "source_id": "source-A", "predicted": "UNIT", "adjudicated": "UNIT"},
        {"record_id": "cal-a2", "source_id": "source-A", "predicted": "UNIT", "adjudicated": "NOT_UNIT"},
        {"record_id": "cal-b1", "source_id": "source-B", "predicted": "NOT_UNIT", "adjudicated": "NOT_UNIT"},
    ]
    targets = [
        {"target_id": "target-01", "context_id": "target-family-01", "raw_text": "甲乙",
         "responses": [{"source_id": "source-A", "response": "UNIT"},
                       {"source_id": "source-B", "response": "NOT_UNIT"}]},
        {"target_id": "target-02", "context_id": "target-family-02", "raw_text": "丙丁",
         "responses": [{"source_id": "source-A", "response": "UNSURE"}]},
    ]
    result = run_calibration_target_separation(
        calibration, {"source-A": "cohort-1", "source-B": "cohort-1"},
        ["cal-family-01", "cal-family-02", "cal-family-03"], targets,
    )
    assert result["boundary_audit"]["calibration_labels_in_target_payload"] is False
    assert result["target_result"]["observations"][0]["status"] == "CONFLICT"
    assert result["target_result"]["observations"][1]["status"] == "UNKNOWN"
    print(json.dumps({"boundary_audit": result["boundary_audit"],
                      "target_result": result["target_result"],
                      "source_estimates": result["calibration_result"]["source_estimates"]},
                     ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
