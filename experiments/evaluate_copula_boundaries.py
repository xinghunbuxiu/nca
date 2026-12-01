"""Compare current parser behavior with a bounded copula surface policy."""
import json
from collections import Counter
from pathlib import Path
from nca.copula import assess_copula
from nca.facts import parse_sentence

CORPUS = Path(__file__).resolve().parents[1] / "data" / "nca_1_5c_copula_corpus.jsonl"

def load_corpus():
    rows = [json.loads(line) for line in CORPUS.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("duplicate corpus IDs")
    if {r["split"] for r in rows} != {"train", "test"}:
        raise ValueError("corpus must contain train and test splits")
    return rows

def evaluate(rows):
    baseline, candidate, details = Counter(), Counter(), []
    for row in rows:
        parsed = parse_sentence(row["sentence"], source="NCA-1.5c evaluation")
        observed = assess_copula(row["sentence"]).status
        expected = row["gold_action"]
        baseline_ok = (
            (expected == "PROPERTY_CANDIDATE" and parsed.fact is not None)
            or (expected in {"NOMINAL_NEEDS_CONTEXT", "NEGATED_NOMINAL_NEEDS_CONTEXT"} and parsed.status == "AMBIGUOUS")
            or (expected == "EXPLICIT_RELATION" and parsed.fact is not None)
        )
        candidate_ok = (observed == expected and
                        (expected != "EXPLICIT_RELATION" or parsed.fact is not None))
        baseline["correct" if baseline_ok else "error"] += 1
        candidate["correct" if candidate_ok else "error"] += 1
        details.append({"id": row["id"], "split": row["split"], "phenomenon": row["phenomenon"],
                        "expected": expected, "baseline_parser_status": parsed.status,
                        "baseline_fact": parsed.fact is not None, "candidate_status": observed,
                        "baseline_correct": baseline_ok, "candidate_correct": candidate_ok})
    def split_summary(split):
        subset = [d for d in details if d["split"] == split]
        return {"total": len(subset), "baseline_correct": sum(d["baseline_correct"] for d in subset),
                "candidate_correct": sum(d["candidate_correct"] for d in subset)}
    total = len(rows)
    phenomena = sorted({d["phenomenon"] for d in details})
    return {"milestone": "NCA-1.5c", "corpus_size": total,
            "train_size": sum(r["split"] == "train" for r in rows),
            "test_size": sum(r["split"] == "test" for r in rows),
            "baseline_current_parser": {"correct": baseline["correct"], "errors": baseline["error"],
                                        "accuracy": baseline["correct"] / total if total else 0.0},
            "candidate_surface_policy": {"correct": candidate["correct"], "errors": candidate["error"],
                                         "accuracy": candidate["correct"] / total if total else 0.0},
            "by_split": {"train": split_summary("train"), "test": split_summary("test")},
            "by_phenomenon": {name: {"total": sum(d["phenomenon"] == name for d in details),
                "baseline_correct": sum(d["phenomenon"] == name and d["baseline_correct"] for d in details),
                "candidate_correct": sum(d["phenomenon"] == name and d["candidate_correct"] for d in details)}
                for name in phenomena}, "details": details}

def main():
    print(json.dumps(evaluate(load_corpus()), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
