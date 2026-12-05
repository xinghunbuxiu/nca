"""SEGMENTATION-09 deterministic synthetic query-budget experiment."""
import json
from nca.segmentation09_adjudication_policy import select_adjudication_queries


def main():
    estimates = {
        "source-a": {"group_id": "group-a", "calibration_count": 30,
                     "posterior_variance": 0.006, "calibration_status": "CALIBRATED"},
        "source-b": {"group_id": "group-b", "calibration_count": 2,
                     "posterior_variance": 0.08, "calibration_status": "CALIBRATED"},
        "source-c": {"group_id": "group-c", "calibration_count": 0,
                     "posterior_variance": 0.25, "calibration_status": "UNCALIBRATED"},
    }
    rows = [
        {"target_id": "obs-01", "context_id": "ctx-1", "raw_text": "表达甲",
         "response_pattern": [{"source_id": "source-a", "response": "UNIT"},
                              {"source_id": "source-b", "response": "UNIT"},
                              {"source_id": "source-c", "response": "UNIT"}]},
        {"target_id": "obs-02", "context_id": "ctx-2", "raw_text": "表达乙",
         "response_pattern": [{"source_id": "source-a", "response": "UNIT"},
                              {"source_id": "source-b", "response": "NOT_UNIT"},
                              {"source_id": "source-c", "response": "UNSURE"}]},
        {"target_id": "obs-03", "context_id": "ctx-3", "raw_text": "表达丙",
         "response_pattern": [{"source_id": "source-a", "response": "UNIT"},
                              {"source_id": "source-b", "response": "UNSURE"},
                              {"source_id": "source-c", "response": "NOT_UNIT"}]},
        {"target_id": "obs-04", "context_id": "ctx-4", "raw_text": "表达丁",
         "response_pattern": [{"source_id": "source-a", "response": "UNIT"},
                              {"source_id": "source-b", "response": "UNIT"},
                              {"source_id": "source-c", "response": "UNSURE"}]},
    ]
    result = select_adjudication_queries(rows, estimates, budget=2)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
