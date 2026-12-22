"""Run the authored context-boundary profile fixture."""
import json
from pathlib import Path
from experiments.segmentation11_context_boundary_profiles import audit_context_boundary_profiles


def main():
    observations={"chat-01":"甲山海风乙","chat-02":"丙山海风丁",
        "document-01":"甲山海风乙","document-02":"戊山海风己"}
    contexts={k:"chat" if k.startswith("chat") else "document" for k in observations}
    result=audit_context_boundary_profiles(observations,contexts,min_length=3,max_length=3,
        min_occurrences=3,min_distinct_observations=2,
        min_left_context_diversity=2,min_right_context_diversity=2)
    out=Path("experiments/results"); out.mkdir(parents=True,exist_ok=True)
    (out/"seg11_context_boundary_profiles_01.json").write_text(
        json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# SEG-11 Context Boundary Profiles — Run 01","","Evidence: project-authored controlled fixture only.","",
        f"Candidates: {result['candidate_count']}.","",
        "| Candidate | Occurrences | Active contexts | Shared exact boundary pairs |",
        "|---|---:|---:|---:|"]
    for x in result["candidate_profiles"]:
        lines.append(f"| {x['surface']} | {x['pooled_occurrence_count']} | {x['active_context_count']} | {x['shared_pair_count']} |")
    lines += ["","## Boundary-pair context support",""]
    for item in result["candidate_profiles"]:
        lines.append(f"### {item['surface']}")
        for pair in item["boundary_pair_context_support"]:
            contexts=", ".join(f"{x['context']} ({x['occurrence_count']})" for x in pair["contexts"])
            lines.append(f"- ({pair['left']}, {pair['right']}) — {pair['context_count']} contexts: {contexts}")
    lines += ["","## Interpretation","","Exact immediate left/right character pairs are compared across contexts. Shared pairs indicate recurrence of the same local surface context; disjoint pairs indicate only that no exact pair is shared by all active contexts. Neither outcome establishes wordhood or semantic transfer. All occurrence positions and context provenance are retained. Overlapping candidates are not resolved.","",
        "Synthetic fixture only; no natural-language validity claim. P2 remains blocked.",""]
    (out/"seg11_context_boundary_profiles_01.md").write_text("\n".join(lines),encoding="utf-8")


if __name__=="__main__": main()
