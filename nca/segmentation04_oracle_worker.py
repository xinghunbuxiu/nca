"""Isolated synthetic response oracle for SEGMENTATION-04 validation only."""
from __future__ import annotations
import argparse
import json
import os
import sys


def _alt_id(candidate_ids):
    return "alt:" + "|".join(candidate_ids)


def answer(hidden_rows, public_rows, requests):
    hidden = {row["case_id"]: row for row in hidden_rows}
    public = {row["case_id"]: row for row in public_rows}
    responses = []
    for request in requests:
        case_id = request.get("case_id")
        if case_id not in hidden or case_id not in public:
            raise ValueError("oracle request references unknown case")
        h, p = hidden[case_id], public[case_id]
        by_candidate = {x["candidate_id"]: (x["start"], x["end"]) for x in p["candidates"]}
        if request.get("question") == "IS_THIS_EXACT_OCCURRENCE_A_UNIT":
            candidate_id = request.get("candidate_id")
            if candidate_id not in by_candidate:
                raise ValueError("oracle request references unknown candidate")
            if not h["accepted_alternatives"]:
                response = "UNSURE"
            else:
                span = by_candidate[candidate_id]
                response = ("YES" if any(span in [tuple(x) for x in alternative]
                                         for alternative in h["accepted_alternatives"])
                            else "NO")
            responses.append({"case_id": case_id, "candidate_id": candidate_id,
                              "answer": response})
        elif request.get("question") == "SELECT_A_GROUNDED_COMPLETE_SEGMENTATION":
            offered = request.get("options")
            if not isinstance(offered, list) or len(offered) < 3:
                raise ValueError("invalid contrastive options")
            accepted_ids = []
            for alternative in h["accepted_alternatives"]:
                parts = []
                for span in alternative:
                    matches = [(candidate_id, bounds) for candidate_id, bounds in by_candidate.items()
                               if bounds == tuple(span)]
                    if len(matches) != 1:
                        parts = []
                        break
                    candidate_id, (start, end) = matches[0]
                    parts.append(f"{candidate_id}@{start}:{end}")
                if parts:
                    accepted_ids.append("alt:" + "|".join(parts))
            valid = [x for x in accepted_ids if x in offered]
            if len(valid) == 1:
                response = valid[0]
            elif len(valid) > 1 or not h["accepted_alternatives"]:
                response = "UNSURE"
            else:
                response = "NONE_OF_THE_ABOVE"
            responses.append({"case_id": case_id, "answer": response})
        else:
            raise ValueError("unsupported oracle question")
    return responses


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold-fd", required=True, type=int)
    args = parser.parse_args()
    with os.fdopen(args.gold_fd, "rb") as stream:
        private = json.loads(stream.read(2_000_000).decode("utf-8"))
    request = json.loads(sys.stdin.buffer.read(2_000_000).decode("utf-8"))
    if set(request) != {"public_cases", "inquiries"}:
        raise ValueError("invalid oracle request schema")
    responses = answer(private["hidden_cases"], request["public_cases"], request["inquiries"])
    sys.stdout.write(json.dumps({"responses": responses}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
