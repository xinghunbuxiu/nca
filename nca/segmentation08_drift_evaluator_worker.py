"""SEGMENTATION-08 evaluator-only audit of calibration-to-target transfer.

Private target gold is accepted only here. Output is aggregate-only; this worker
is not part of the target learner process.
"""
import json
import sys


def audit(payload):
    if not isinstance(payload, dict) or set(payload) != {"schema_version", "observations", "target_gold", "source_estimates"}:
        raise ValueError("invalid evaluator payload schema")
    if payload["schema_version"] != 1:
        raise ValueError("unsupported evaluator schema")
    gold = payload["target_gold"]
    estimates = payload["source_estimates"]
    observations = payload["observations"]
    if not isinstance(gold, dict) or not isinstance(estimates, dict) or not isinstance(observations, list):
        raise ValueError("invalid evaluator payload values")
    seen = set()
    counts = {source: [0, 0] for source in estimates}
    for row in observations:
        if set(row) != {"target_id", "response_pattern"} or row["target_id"] in seen:
            raise ValueError("invalid or duplicate evaluator observation")
        seen.add(row["target_id"])
        if row["target_id"] not in gold:
            raise ValueError("missing private target gold")
        expected = gold[row["target_id"]]
        if expected not in {"UNIT", "NOT_UNIT"}:
            raise ValueError("invalid target gold value")
        for response in row["response_pattern"]:
            source, answer = response["source_id"], response["response"]
            if source not in counts:
                raise ValueError("unknown source in evaluator input")
            if answer == "UNSURE":
                continue
            counts[source][0] += int(answer == expected)
            counts[source][1] += 1
    if set(gold) != seen:
        raise ValueError("gold/observation ID mismatch")
    summary = {}
    for source, (correct, answered) in counts.items():
        estimate = estimates[source]
        target_accuracy = correct / answered if answered else None
        calibration_mean = estimate["posterior_mean"]
        gap = target_accuracy - calibration_mean if target_accuracy is not None else None
        n = answered
        status = "INSUFFICIENT_TARGET_SAMPLE" if n < 5 else (
            "TARGET_BELOW_CALIBRATION" if gap <= -0.2 else
            "TARGET_ABOVE_CALIBRATION" if gap >= 0.2 else "NO_LARGE_GAP_OBSERVED"
        )
        summary[source] = {
            "calibration_count": estimate["calibration_count"],
            "calibration_mean": calibration_mean,
            "target_answered_count": n,
            "target_correct_count": correct,
            "target_accuracy": target_accuracy,
            "target_minus_calibration_gap": gap,
            "audit_status": status,
        }
    return {
        "schema_version": 1,
        "source_transfer_audit": summary,
        "target_gold_returned": False,
        "per_example_correctness_returned": False,
        "warning": "Evaluator-only retrospective audit; target correctness is not observable to an unlabelled target learner.",
    }


def main():
    payload = json.load(sys.stdin)
    json.dump(audit(payload), sys.stdout, sort_keys=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2)
