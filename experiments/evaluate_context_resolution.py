"""Evaluate exact context-supported resolution on a small controlled corpus."""
import json
from collections import Counter
from pathlib import Path
from nca.context_resolution import (
    EntityTypeEvidence, IdentityEvidence, RoleEvidence, resolve_nominal_copula,
)

CORPUS = Path(__file__).resolve().parents[1] / "data" / "nca_1_5d_context_corpus.jsonl"

def load_corpus():
    rows = [json.loads(line) for line in CORPUS.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("duplicate corpus IDs")
    if {r["split"] for r in rows} != {"train", "test"}:
        raise ValueError("corpus must contain train and test splits")
    return rows

def evaluate(rows):
    counts = Counter()
    details = []
    for row in rows:
        ev = row["evidence"]
        entity_types = [EntityTypeEvidence(*item) for item in ev["entity_types"]]
        identities = [IdentityEvidence(*item) for item in ev["identities"]]
        roles = [RoleEvidence(*item) for item in ev["roles"]]
        sent = row["sentence"]
        resolved = resolve_nominal_copula(sent["subject"], sent["predicate"],
                                          entity_types, identities, roles)
        baseline_correct = row["gold_status"] == "NEEDS_CONTEXT"
        candidate_correct = (resolved.status == row["gold_status"]
                             and resolved.relation == row["gold_relation"])
        counts["baseline_correct" if baseline_correct else "baseline_error"] += 1
        counts["candidate_correct" if candidate_correct else "candidate_error"] += 1
        details.append({
            "id": row["id"], "split": row["split"], "gold_status": row["gold_status"],
            "gold_relation": row["gold_relation"], "observed_status": resolved.status,
            "observed_relation": resolved.relation, "evidence_sources": list(resolved.evidence),
            "baseline_no_context_correct": baseline_correct,
            "context_candidate_correct": candidate_correct,
        })
    def split_summary(split):
        items = [d for d in details if d["split"] == split]
        return {"total": len(items),
                "baseline_no_context_correct": sum(d["baseline_no_context_correct"] for d in items),
                "context_candidate_correct": sum(d["context_candidate_correct"] for d in items)}
    total = len(rows)
    return {
        "milestone": "NCA-1.5d", "corpus_size": total,
        "train_size": sum(r["split"] == "train" for r in rows),
        "test_size": sum(r["split"] == "test" for r in rows),
        "baseline_no_context": {"correct": counts["baseline_correct"],
                                "accuracy": counts["baseline_correct"] / total if total else 0.0},
        "context_candidate": {"correct": counts["candidate_correct"],
                              "errors": counts["candidate_error"],
                              "accuracy": counts["candidate_correct"] / total if total else 0.0},
        "by_split": {"train": split_summary("train"), "test": split_summary("test")},
        "details": details,
    }

def main():
    print(json.dumps(evaluate(load_corpus()), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
