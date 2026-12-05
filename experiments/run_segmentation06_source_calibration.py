"""Deterministic synthetic sanity check for SEGMENTATION-06 calibration."""
import json

from nca.segmentation06_source_calibration import CalibrationRecord, estimate_source_reliability


def main():
    records = [
        CalibrationRecord("cal-01", "source-A", "UNIT", "UNIT"),
        CalibrationRecord("cal-02", "source-A", "UNIT", "NOT_UNIT"),
        CalibrationRecord("cal-03", "source-A", "NOT_UNIT", "NOT_UNIT"),
        CalibrationRecord("cal-04", "source-B", "UNIT", "UNIT"),
    ]
    result = estimate_source_reliability(
        records, {"source-A": "cohort-1", "source-B": "cohort-1"},
        alpha_prior=1, beta_prior=1,
    )
    assert result["source_estimates"]["source-A"]["posterior_alpha"] == 3.0
    assert result["source_estimates"]["source-A"]["posterior_beta"] == 2.0
    assert result["source_estimates"]["source-B"]["calibration_count"] == 1
    assert result["source_estimates"]["source-A"]["dependence_status"] == "SHARED_CORRELATION_GROUP"
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
