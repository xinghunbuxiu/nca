"""Run and report the authored SEG-11 alignment robustness matrix."""
import json
from pathlib import Path
from experiments.segmentation11_alignment_robustness import run_robustness_matrix


def main():
    result = run_robustness_matrix()
    output = Path("experiments/results/seg11_alignment_robustness_01.json")
    report = Path("experiments/results/seg11_alignment_robustness_01.md")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\\n", encoding="utf-8")
    lines = [
        "# SEGMENTATION-11 Alignment Robustness Matrix — Development Run 01", "",
        "**Evidence:** project-authored controlled fixture only.",
        "**Isolation:** expected spans, scenario families and edit descriptions are evaluator-only.",
        "**Generator:** unchanged. **Selection:** none; all qualifying hypotheses retained.", "",
        "## Family summary", "",
        "| Family | Scenarios | Span recovered | Expected span rank 1 | Hypotheses | Off-target |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for family, row in result["families"].items():
        lines.append(f"| {family} | {row['scenario_count']} | {row['expected_span_recovery_count']} | {row['expected_span_top_rank_count']} | {row['total_hypotheses']} | {row['total_off_target_hypotheses']} |")
    lines += ["", "## Scenario-level audit", "",
        "| Scenario | Target | Expected span | Recovered | Best rank | Candidates on span | Hypotheses | Off-target |",
        "|---|---|---|---:|---:|---|---:|---:|"]
    for row in result["scenarios"]:
        span = row["expected_span"]
        candidates = ", ".join(row["competing_candidates_on_expected_span"]) or "—"
        lines.append(f"| {row['id']} | {row['target']} | [{span['start']}, {span['end']}) {span['surface']} | {row['expected_span_recovered']} | {row['expected_span_best_rank']} | {candidates} | {row['hypothesis_count']} | {row['off_target_hypothesis_count']} |")
    lines += ["", "## Interpretation", "",
        "This matrix separates left/right context changes, insertion/substitution/deletion at different positions, and multiple candidates competing for one span. Four endpoint rates remain separate descriptive fields; no composite score or winner is calculated. A recovered expected span is only a controlled-fixture observation. Rank 1 is not linguistic correctness.",
        "",
        "The candidate list is frozen and the core proposer is not invoked or modified. Expected spans and scenario metadata are consulted only after enumeration. No natural-language corpus was downloaded; P2 remains blocked.", ""]
    report.write_text("\\n".join(lines), encoding="utf-8")
    print(json.dumps({"families":result["families"],"scenario_count":len(result["scenarios"]),
        "expected_span_recovered":sum(x["expected_span_recovered"] for x in result["scenarios"])},
        ensure_ascii=False,sort_keys=True))


if __name__ == "__main__":
    main()
