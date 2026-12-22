"""Run context-pooling sensitivity on a fixed authored fixture."""
import json
from pathlib import Path
from experiments.segmentation11_context_pooling_sensitivity import audit_context_pooling_sensitivity


def main():
    obs={"chat-01":"甲山海风乙","chat-02":"丙山海风丁",
         "document-01":"戊山海风己","document-02":"庚山海风辛"}
    contexts={key:"chat" if key.startswith("chat") else "document" for key in obs}
    result=audit_context_pooling_sensitivity(obs,contexts,min_length=2,max_length=3,min_occurrences=3,
        min_distinct_observations=2,min_left_context_diversity=2,min_right_context_diversity=2)
    out=Path("experiments/results"); out.mkdir(parents=True,exist_ok=True)
    (out/"seg11_context_pooling_sensitivity_01.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# SEG-11 Context Pooling Sensitivity — Run 01","","Evidence: project-authored controlled fixture only.","",
        f"Pooled candidates: {result['pooled_candidate_count']}; local union: {result['local_union_candidate_count']}; pooled-only: {result['pooled_only_candidate_count']}.","",
        "| Context | Local candidate count |","|---|---:|"]
    for context,count in result["local_candidate_counts"].items(): lines.append(f"| {context} | {count} |")
    lines += ["","## Pooled-only candidates",""]
    for item in result["candidate_profiles"]:
        if item["discovery_mode"]=="POOLED_ONLY":
            detail=", ".join(f"{x['context']}: {x['occurrence_count']} occurrences / {x['distinct_observation_count']} observations" for x in item["context_profile"])
            lines.append(f"- {item['surface']} — pooled occurrences {item['pooled_occurrence_count']}; {detail}.")
    lines += ["","## Interpretation","","Pooled-only discovery means thresholds are met only after combining contexts. It does not establish linguistic transfer. Local non-discovery is not a negative label. Overlapping hypotheses remain unresolved; no segmentation path is selected.","",
        "Synthetic fixture only; no linguistic or semantic validity claim. No external corpus downloaded; P2 remains blocked.",""]
    (out/"seg11_context_pooling_sensitivity_01.md").write_text("\n".join(lines),encoding="utf-8")


if __name__=="__main__": main()
