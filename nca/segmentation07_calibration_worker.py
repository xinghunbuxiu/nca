"""SEGMENTATION-07 calibration subprocess. Receives adjudicated calibration records only."""
import json
import sys
from nca.segmentation06_source_calibration import CalibrationRecord, estimate_source_reliability


def main():
    payload = json.load(sys.stdin)
    if not isinstance(payload, dict) or set(payload) != {"schema_version", "records", "source_groups", "prior"}:
        raise ValueError("invalid calibration payload schema")
    if payload["schema_version"] != 1 or set(payload["prior"]) != {"alpha", "beta"}:
        raise ValueError("invalid calibration payload version or prior")
    records = []
    for row in payload["records"]:
        if not isinstance(row, dict) or set(row) != {"record_id", "source_id", "predicted", "adjudicated"}:
            raise ValueError("invalid calibration record schema")
        records.append(CalibrationRecord(**row))
    result = estimate_source_reliability(
        records, payload["source_groups"],
        alpha_prior=payload["prior"]["alpha"], beta_prior=payload["prior"]["beta"],
    )
    json.dump(result, sys.stdout, sort_keys=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2)
