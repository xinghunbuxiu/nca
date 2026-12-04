"""Private LEXICON-02 evaluator worker; do not expose as learner API."""
from __future__ import annotations

import argparse
import json
import os
import sys

from nca.lexicon02_fixture import HiddenEvaluator, _GoldRecord


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold-fd", required=True, type=int)
    args = parser.parse_args()
    with os.fdopen(args.gold_fd, "rb") as stream:
        raw_gold = stream.read(1_000_000)
    records_data = json.loads(raw_gold.decode("utf-8"))
    records = []
    for row in records_data:
        if set(row) != {"observation_id", "target_span", "concept_id", "family_id", "split"}:
            raise ValueError("invalid evaluator record schema")
        records.append(_GoldRecord(
            observation_id=row["observation_id"],
            target_span=tuple(row["target_span"]),
            concept_id=row["concept_id"],
            family_id=row["family_id"],
            split=row["split"],
        ))
    evaluator = HiddenEvaluator(records)
    request = json.loads(sys.stdin.buffer.read(1_000_000).decode("utf-8"))
    if set(request) != {"segmentation_predictions", "grounding_predictions"}:
        raise ValueError("invalid prediction request schema")
    segmentation = evaluator.evaluate_segmentation(request["segmentation_predictions"])
    grounding = evaluator.evaluate_grounding_clusters(request["grounding_predictions"])
    # Only aggregate metrics cross back to the trusted harness.
    sys.stdout.write(json.dumps(
        {"segmentation": segmentation, "grounding": grounding},
        ensure_ascii=False, sort_keys=True,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
