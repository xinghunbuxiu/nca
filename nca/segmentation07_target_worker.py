"""SEGMENTATION-07 target subprocess. Receives unlabelled target observations only."""
import hashlib
import json
import sys

ALLOWED_RESPONSES = {"UNIT", "NOT_UNIT", "UNSURE"}


def validate_target_payload(payload):
    if not isinstance(payload, dict) or set(payload) != {
        "schema_version", "target_observations", "source_reliability"
    } or payload["schema_version"] != 1:
        raise ValueError("invalid target learner payload schema")
    reliability = payload["source_reliability"]
    if not isinstance(reliability, dict) or set(reliability) != {
        "method", "source_estimates", "group_sizes"
    }:
        raise ValueError("invalid public reliability summary")
    estimates = reliability["source_estimates"]
    rows = payload["target_observations"]
    if not isinstance(rows, list):
        raise ValueError("target_observations must be a list")
    seen = set()
    output = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {
            "target_id", "context_id", "raw_text", "responses"
        }:
            raise ValueError("target observation contains forbidden or missing fields")
        if not all(isinstance(row[k], str) and row[k] for k in ("target_id", "context_id", "raw_text")):
            raise ValueError("invalid target observation identifiers or text")
        if row["target_id"] in seen:
            raise ValueError("duplicate target ID")
        seen.add(row["target_id"])
        if not isinstance(row["responses"], list):
            raise ValueError("responses must be a list")
        observed = []
        for response in row["responses"]:
            if not isinstance(response, dict) or set(response) != {"source_id", "response"}:
                raise ValueError("invalid target response schema")
            source, answer = response["source_id"], response["response"]
            if source not in estimates or answer not in ALLOWED_RESPONSES:
                raise ValueError("unknown source or invalid target response")
            observed.append({"source_id": source, "response": answer,
                             "calibration_status": estimates[source]["calibration_status"]})
        answers = {x["response"] for x in observed if x["response"] != "UNSURE"}
        status = "CONFLICT" if len(answers) > 1 else (
            "UNKNOWN" if not answers or any(x["response"] == "UNSURE" for x in observed)
            else "UNRESOLVED_SINGLE_PATTERN"
        )
        output.append({"target_id": row["target_id"], "context_id": row["context_id"],
                       "response_pattern": observed, "status": status})
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    return {"schema_version": 1, "target_digest": digest,
            "target_count": len(output), "observations": output,
            "calibration_labels_received": False, "target_labels_received": False,
            "majority_vote_used": False, "posterior_target_decision_made": False}


def main():
    payload = json.load(sys.stdin)
    json.dump(validate_target_payload(payload), sys.stdout, sort_keys=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2)
