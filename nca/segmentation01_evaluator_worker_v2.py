"""Private SEGMENTATION-01 v2 evaluator worker; never expose as learner API."""
from __future__ import annotations

import argparse
import json
import os
import sys

from nca.segmentation01_fixture_v2 import (
    HiddenSegmentationEvaluator,
    _Gold,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold-fd", required=True, type=int)
    args = parser.parse_args()
    with os.fdopen(args.gold_fd, "rb") as stream:
        raw_gold = stream.read(2_000_000)
    records_data = json.loads(raw_gold.decode("utf-8"))
    records = []
    for row in records_data:
        if set(row) != {
            "observation_id", "target_spans", "family_id", "split",
            "known_expression_case", "text_length",
        }:
            raise ValueError("invalid evaluator record schema")
        records.append(_Gold(
            observation_id=row["observation_id"],
            target_spans=tuple(tuple(span) for span in row["target_spans"]),
            family_id=row["family_id"],
            split=row["split"],
            known_expression_case=row["known_expression_case"],
            text_length=row["text_length"],
        ))
    evaluator = HiddenSegmentationEvaluator(records)
    request = json.loads(sys.stdin.buffer.read(2_000_000).decode("utf-8"))
    if set(request) != {"predictions"}:
        raise ValueError("invalid prediction request schema")
    metrics = evaluator.evaluate(request["predictions"])
    sys.stdout.write(json.dumps(metrics, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
