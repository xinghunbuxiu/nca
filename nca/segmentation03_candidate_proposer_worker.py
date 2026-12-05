"""Subprocess entry point for the raw-text SEGMENTATION-03 proposer."""
from __future__ import annotations

import json
import sys

from nca.segmentation03_candidate_proposer import propose_candidates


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
                raise ValueError("invalid public observation")
            if row["observation_id"] in observations:
                raise ValueError("duplicate observation ID")
            observations[row["observation_id"]] = row["text"]
        proposal = propose_candidates(observations)
        if proposal["input_digest"] != payload["input_digest"]:
            raise ValueError("input digest mismatch")
        json.dump(proposal, sys.stdout, ensure_ascii=False, sort_keys=True)
        return 0
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
