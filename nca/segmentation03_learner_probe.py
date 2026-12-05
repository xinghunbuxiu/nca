"""Protocol-only learner probe; intentionally emits an empty proposal."""
from __future__ import annotations

import json
import sys

from nca.segmentation03_proposal import public_observation_digest


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict) or set(payload) != {
            "schema_version", "input_digest", "observations"
        } or payload["schema_version"] != 1:
            raise ValueError("invalid public payload schema")
        observations = {}
        for row in payload["observations"]:
            if not isinstance(row, dict) or set(row) != {"observation_id", "text"}:
                raise ValueError("invalid public observation row")
            observations[row["observation_id"]] = row["text"]
        digest = public_observation_digest(observations)
        if digest != payload["input_digest"]:
            raise ValueError("public input digest mismatch")
        result = {
            "schema_version": 1,
            "input_digest": digest,
            "learner_id": "segmentation03-protocol-probe",
            "run_id": "probe-empty-001",
            "candidates": [],
            "evidence": [],
        }
        json.dump(result, sys.stdout, ensure_ascii=False, sort_keys=True)
        return 0
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
