"""Aggregate-only private evaluator for SEGMENTATION-03 candidate inventory."""
from __future__ import annotations
import argparse,json,os,sys
from nca.segmentation03_fixture import HiddenSegmentation03Evaluator,_Gold03
from nca.segmentation02_fixture import PublicDataset,PublicObservation


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--gold-fd",required=True,type=int)
    args=parser.parse_args()
    with os.fdopen(args.gold_fd,"rb") as stream: data=json.loads(stream.read(2_000_000).decode())
    records=[]
    for r in data:
        required={"observation_id","target_spans","family_id","split","text_length","unknown_case"}
        if set(r)!=required: raise ValueError("invalid private evaluator record schema")
        records.append(_Gold03(r["observation_id"],tuple(tuple(x) for x in r["target_spans"]),
                               r["family_id"],r["split"],r["text_length"],r["unknown_case"]))
    request=json.loads(sys.stdin.buffer.read(2_000_000).decode())
    if set(request)!={"split","candidate_surfaces","validation_public"}:
        raise ValueError("invalid evaluator request schema")
    public=PublicDataset(1,tuple(PublicObservation(x["observation_id"],x["text"])
                                 for x in request["validation_public"]))
    evaluator=HiddenSegmentation03Evaluator(records)
    evaluator.bind_public_validation(public)
    result=evaluator.evaluate_candidates(request["split"],request["candidate_surfaces"])
    sys.stdout.write(json.dumps(result,ensure_ascii=False,sort_keys=True))
    return 0

if __name__=="__main__": raise SystemExit(main())
