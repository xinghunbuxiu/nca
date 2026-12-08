"""Aggregate-only SEGMENTATION-04 evaluator worker."""
from __future__ import annotations
import argparse
import json
import os
import sys

from nca.segmentation04_fixture import HiddenSegmentation04Evaluator, _HiddenCase


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold-fd", required=True, type=int)
    args = parser.parse_args()
    with os.fdopen(args.gold_fd, "rb") as stream:
        raw = json.loads(stream.read(2_000_000).decode("utf-8"))
    hidden = []
    for row in raw:
        if set(row) != {"case_id", "accepted_alternatives", "inventory_complete", "scenario"}:
            raise ValueError("invalid private evaluator record")
        hidden.append(_HiddenCase(
            row["case_id"],
            tuple(tuple(tuple(span) for span in alt) for alt in row["accepted_alternatives"]),
            row["inventory_complete"],
            row["scenario"],
        ))
    request = json.loads(sys.stdin.buffer.read(2_000_000).decode("utf-8"))
    if set(request) != {"split", "predictions"} or request["split"] != "validation":
        raise ValueError("only validation prediction requests are permitted")
    result = HiddenSegmentation04Evaluator(hidden).evaluate(request["predictions"])
    sys.stdout.write(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
