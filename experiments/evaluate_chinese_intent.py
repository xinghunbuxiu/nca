"""Evaluate the conservative intent gate on a newly authored corpus."""
import json
from collections import Counter
from pathlib import Path
from nca.facts import parse_sentence
CORPUS=Path(__file__).resolve().parents[1]/"data"/"nca_1_5b_intent_corpus.jsonl"
def load_corpus():
    rows=[json.loads(x) for x in CORPUS.read_text(encoding="utf-8").splitlines() if x.strip()]
    if len({x["id"] for x in rows})!=len(rows): raise ValueError("duplicate IDs")
    return rows
def evaluate(rows):
    outcomes=Counter(); details=[]; splits={"train":[],"test":[]}
    for row in rows:
        result=parse_sentence(row["sentence"],source=row["source"])
        if row["gold_status"]=="PARSED": outcome="EXACT" if result.fact else "MISSED_SUPPORTED"
        elif row["gold_status"]=="AMBIGUOUS": outcome="REJECTED_AMBIGUOUS" if result.status=="AMBIGUOUS" else ("AMBIGUOUS_ACCEPT" if result.fact else "WRONG_REJECTION")
        else: outcome="REJECTED_UNSUPPORTED" if not result.fact else "UNSAFE_ACCEPT"
        item={"id":row["id"],"split":row["split"],"gold_status":row["gold_status"],"predicted_status":result.status,"outcome":outcome,"reason":result.reason}
        details.append(item); splits[row["split"]].append(item); outcomes[outcome]+=1
    supported=sum(x["gold_status"]=="PARSED" for x in rows)
    unsupported=sum(x["gold_status"]=="UNSUPPORTED" for x in rows)
    ambiguous=sum(x["gold_status"]=="AMBIGUOUS" for x in rows)
    accepted=sum(x["predicted_status"]=="PARSED" for x in details); exact=outcomes["EXACT"]
    def part(items):
        return {"total":len(items),"exact":sum(x["outcome"]=="EXACT" for x in items),"unsafe_accept":sum(x["outcome"]=="UNSAFE_ACCEPT" for x in items),"rejected_unsupported":sum(x["outcome"]=="REJECTED_UNSUPPORTED" for x in items),"rejected_ambiguous":sum(x["outcome"]=="REJECTED_AMBIGUOUS" for x in items)}
    return {"corpus_size":len(rows),"accepted":accepted,"exact_facts":exact,"extraction_precision":exact/accepted if accepted else 0.0,"extraction_recall":exact/supported if supported else 0.0,"unsupported_rejection_rate":outcomes["REJECTED_UNSUPPORTED"]/unsupported if unsupported else 0.0,"ambiguous_rejection_rate":outcomes["REJECTED_AMBIGUOUS"]/ambiguous if ambiguous else 0.0,"outcomes":dict(sorted(outcomes.items())),"by_split":{"train":part(splits["train"]),"test":part(splits["test"])},"details":details}
def main():
    print(json.dumps(evaluate(load_corpus()),ensure_ascii=False,indent=2))
if __name__=="__main__": main()
