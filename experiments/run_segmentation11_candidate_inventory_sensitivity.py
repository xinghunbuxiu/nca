"""Run candidate-inventory sensitivity diagnostic and write artifacts."""
import json
from pathlib import Path
from experiments.segmentation11_candidate_inventory_sensitivity import run_inventory_sensitivity


def main():
    result=run_inventory_sensitivity()
    out=Path("experiments/results/seg11_candidate_inventory_sensitivity_01.json")
    md=Path("experiments/results/seg11_candidate_inventory_sensitivity_01.md")
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    lines=[
        "# SEGMENTATION-11 Candidate Inventory Sensitivity — Run 01","",
        "**Evidence:** project-authored controlled fixture only.",
        "**Isolation:** expected spans are evaluator-only; candidate inventories and targets alone enter enumeration.",
        "**Thresholds:** candidate and target coverage each 2/3. **Selection:** none; all hypotheses retained.","",
        "| Case | Target | Candidate lengths | Expected span candidates | Ranks | Top-rank count | Hypotheses |",
        "|---|---|---|---|---|---:|---:|",
    ]
    for row in result["cases"]:
        ranks=", ".join(f"{x['candidate']}:{x['rank']} ({x['normalized_lcs_similarity']:.3f})" for x in row["expected_span_candidate_ranks"]) or "—"
        candidates=", ".join(row["expected_span_candidates"]) or "—"
        lines.append(f"| {row['id']} | {row['target']} | {row['candidate_lengths']} | {candidates} | {ranks} | {row['top_rank_count']} | {row['hypothesis_count']} |")
    lines += ["","## Interpretation","",
        "The low-coverage length-imbalanced case tests the existing 2/3 candidate-coverage threshold: a four-codepoint candidate with only two aligned codepoints against a three-codepoint target is excluded by candidate coverage while staying within the maximum length delta. This is a consequence of the declared threshold, not evidence that the candidate is linguistically invalid. Matched-length candidates can remain simultaneous hypotheses. The inspection rank and normalized LCS similarity are diagnostics only; neither establishes correctness.","",
        "No core proposer change, no gold span passed to enumeration, and no natural corpus download. P2 remains BLOCKED.",""]
    md.write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"cases":len(result["cases"]),"recovered":sum(x["expected_span_recovered"] for x in result["cases"])},ensure_ascii=False))


if __name__=="__main__":
    main()
