"""Evaluate the finite Chinese fact parser against the NCA-1.5a gold corpus."""
from __future__ import annotations
import json
from collections import Counter
from pathlib import Path
from nca.facts import parse_sentence

CORPUS = Path(__file__).resolve().parents[1] / "data" / "nca_1_5a_corpus.jsonl"

def load_corpus(path: Path = CORPUS) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [row["id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("corpus IDs must be unique")
    for row in rows:
        if row["split"] not in {"train", "test"}:
            raise ValueError(f"invalid split: {row['id']}")
        if row["gold_status"] not in {"PARSED", "UNSUPPORTED", "AMBIGUOUS"}:
            raise ValueError(f"invalid gold status: {row['id']}")
        if (row["gold_status"] == "PARSED") != (row["gold_fact"] is not None):
            raise ValueError(f"gold fact/status mismatch: {row['id']}")
    return rows

def evaluate(rows: list[dict]) -> dict:
    counts: Counter[str] = Counter()
    accepted = exact = 0
    details = []
    for row in rows:
        result = parse_sentence(row["sentence"], source=row["source"])
        predicted = None
        if result.fact is not None:
            accepted += 1
            predicted = {k: getattr(result.fact, k) for k in ("subject","relation","object","polarity")}
        correct = row["gold_status"] == "PARSED" and predicted == row["gold_fact"]
        if correct:
            exact += 1
            outcome = "EXACT"
        elif row["gold_status"] == "PARSED":
            outcome = "MISSED_OR_WRONG"
        elif row["gold_status"] == "UNSUPPORTED" and predicted is not None:
            outcome = "UNSAFE_ACCEPT"
        elif row["gold_status"] == "AMBIGUOUS" and predicted is not None:
            outcome = "AMBIGUOUS_ACCEPT"
        else:
            outcome = "REJECTED_AS_EXPECTED"
        counts[outcome] += 1
        details.append({"id":row["id"],"split":row["split"],"gold_status":row["gold_status"],
                        "parser_status":result.status,"outcome":outcome})
    supported=sum(r["gold_status"]=="PARSED" for r in rows)
    unsupported=sum(r["gold_status"]=="UNSUPPORTED" for r in rows)
    ambiguous=sum(r["gold_status"]=="AMBIGUOUS" for r in rows)
    def split_report(split):
        items=[d for d in details if d["split"]==split]
        return {"total":len(items),"exact":sum(x["outcome"]=="EXACT" for x in items),
                "unsafe_accept":sum(x["outcome"]=="UNSAFE_ACCEPT" for x in items),
                "ambiguous_accept":sum(x["outcome"]=="AMBIGUOUS_ACCEPT" for x in items),
                "missed_or_wrong":sum(x["outcome"]=="MISSED_OR_WRONG" for x in items)}
    return {
        "corpus_size":len(rows),"accepted":accepted,"exact_facts":exact,
        "extraction_precision":exact/accepted if accepted else 0.0,
        "extraction_recall":exact/supported if supported else 0.0,
        "supported_examples":supported,"unsupported_examples":unsupported,
        "unsupported_rejection_rate":(unsupported-counts["UNSAFE_ACCEPT"])/unsupported if unsupported else 0.0,
        "ambiguous_examples":ambiguous,
        "ambiguous_rejection_rate":(ambiguous-counts["AMBIGUOUS_ACCEPT"])/ambiguous if ambiguous else 0.0,
        "outcomes":dict(sorted(counts.items())),
        "by_split":{"train":split_report("train"),"test":split_report("test")},
        "details":details}

def main():
    print(json.dumps(evaluate(load_corpus()),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
