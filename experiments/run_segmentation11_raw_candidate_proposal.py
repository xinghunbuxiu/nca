"""Execute the frozen controlled SEG-11 raw proposal comparison and write reports."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from experiments.segmentation11_raw_candidate_proposal import propose_raw_candidates

TRAINING = {"train-01": "甲乙丙甲乙丙", "train-02": "甲乙丙甲乙", "train-03": "甲乙丙"}
TARGETS = {"target-01": "壬甲乙丙甲乙丙癸", "target-02": "辛甲乙壬", "target-03": "完全未见"}
TRAINING_CONTEXTS = {"train-01": "context-A", "train-02": "context-B", "train-03": "context-C"}

def build_result():
    common = dict(min_length=1, max_length=3, min_occurrences=3, min_distinct_observations=2, max_candidates=128, code_revision="SEG11-RAW-PROPOSAL-FIXTURE-01")
    overlap = propose_raw_candidates(TRAINING, TARGETS, method="FREQUENCY_OVERLAP", training_contexts=TRAINING_CONTEXTS, **common)
    longest = propose_raw_candidates(TRAINING, TARGETS, method="LONGEST_MATCH", training_contexts=TRAINING_CONTEXTS, **common)
    if overlap["input_digest"] != longest["input_digest"]:
        raise AssertionError("method comparison must use identical inputs")
    checks = {
        "same_input_across_methods": True,
        "context_provenance_is_recorded": all(any(span["evidence_distinct_context_count"] > 0 for span in target["spans"]) for result in (overlap, longest) for target in result["targets"][:2]),
        "unmatched_target_abstains": all(x["targets"][-1]["decision_state"] == "ABSTAIN" for x in (overlap, longest)),
        "overlap_policy_retains_overlapping_spans": any(a["start"] < b["start"] < a["end"] or b["start"] < a["start"] < b["end"] for a in overlap["targets"][0]["spans"] for b in overlap["targets"][0]["spans"]),
    }
    return {"schema": "NCA-SEG11-RAW-PROPOSAL-COMPARISON-01", "claim_boundary": "CONTROLLED_FIXTURE_ONLY_NOT_LINGUISTIC_VALIDITY", "same_input_digest": overlap["input_digest"], "methods": {"FREQUENCY_OVERLAP": overlap, "LONGEST_MATCH": longest}, "checks": checks}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", default="experiments/results/seg11_raw_candidate_proposal_01.json")
    parser.add_argument("--report", default="experiments/results/seg11_raw_candidate_proposal_01.md")
    args = parser.parse_args()
    result = build_result()
    if not all(result["checks"].values()):
        raise SystemExit("controlled proposal comparison gate failed")
    jp, rp = Path(args.json), Path(args.report)
    jp.parent.mkdir(parents=True, exist_ok=True)
    rp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# SEG-11 Raw Candidate Proposal Comparison 01", "", "Status: CONTROLLED FIXTURE PASS; NOT A NATURAL-LANGUAGE RESULT.", "", "- Same input digest across methods: " + result["same_input_digest"], "- Overlap policy retains overlaps: " + str(result["checks"]["overlap_policy_retains_overlapping_spans"]), "- Unmatched target abstains: " + str(result["checks"]["unmatched_target_abstains"]), "", "| Method | Target | State | Candidate spans | Max evidence contexts |", "|---|---|---:|---:|"]
    for method, value in result["methods"].items():
        for target in value["targets"]:
            lines.append("| " + method + " | " + target["observation_id"] + " | " + target["decision_state"] + " | " + str(len(target["spans"])) + " | " + str(max([s["evidence_distinct_context_count"] for s in target["spans"]] or [0])) + " |")
    lines += ["", "This fixture validates deterministic raw-substring proposal mechanics only. It does not establish word boundaries, lexical units, semantics, or P2 quality."]
    rp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"json": str(jp), "report": str(rp), "checks": result["checks"]}, ensure_ascii=False))

if __name__ == "__main__":
    main()