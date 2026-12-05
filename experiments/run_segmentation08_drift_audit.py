"""SEGMENTATION-08 synthetic calibration-transfer/drift audit."""
import json
from nca.segmentation08_drift_audit import run_transfer_drift_audit


def main():
    sources = ("stable", "degraded", "improved")
    calibration = []
    profiles = {"stable": 9, "degraded": 10, "improved": 2}
    for source, correct in profiles.items():
        for i in range(10):
            predicted = "UNIT" if i < correct else "NOT_UNIT"
            calibration.append({"record_id": f"cal-{source}-{i}", "source_id": source,
                                "predicted": predicted, "adjudicated": "UNIT"})
    targets = []
    for i in range(6):
        targets.append({"target_id": f"target-{i}", "context_id": f"target-family-{i}",
            "raw_text": f"unlabelled-{i}", "responses": [
                {"source_id": "stable", "response": "UNIT"},
                {"source_id": "degraded", "response": "NOT_UNIT" if i % 2 == 0 else "UNIT"},
                {"source_id": "improved", "response": "UNIT"}]})
    result = run_transfer_drift_audit(calibration,
        {"stable": "group-1", "degraded": "group-2", "improved": "group-3"},
        [f"cal-family-{i}" for i in range(30)], targets,
        {f"target-{i}": "UNIT" for i in range(6)})
    print(json.dumps({"boundary_audit": result["boundary_audit"],
        "transfer_audit": result["transfer_audit"]}, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
