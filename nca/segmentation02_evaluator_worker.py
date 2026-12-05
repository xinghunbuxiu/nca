"""Private aggregate-only SEGMENTATION-02 evaluator worker."""
from __future__ import annotations
import argparse, json, os, sys
from nca.segmentation02_fixture import HiddenSegmentation02Evaluator, _Gold


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold-fd", required=True, type=int)
    args = parser.parse_args()
    with os.fdopen(args.gold_fd, "rb") as stream:
        raw = stream.read(2_000_000)
    data = json.loads(raw.decode("utf-8"))
    records = []
    for row in data:
        required = {"observation_id","target_spans","family_id","split","unknown_case","text_length","canary"}
        if set(row) != required:
            raise ValueError("invalid private evaluator record schema")
        records.append(_Gold(row["observation_id"], tuple(tuple(x) for x in row["target_spans"]),
                             row["family_id"], row["split"], row["unknown_case"],
                             row["text_length"], row["canary"]))
    evaluator = HiddenSegmentation02Evaluator(records)
    request = json.loads(sys.stdin.buffer.read(2_000_000).decode("utf-8"))
    if set(request) != {"split","predictions","abstentions"}:
        raise ValueError("invalid evaluator request schema")
    result = evaluator.evaluate(request["split"], request["predictions"], request["abstentions"])
    sys.stdout.write(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
