"""Run SEG-11 factorial topology perturbation audit, version 02."""
import json
from pathlib import Path
from experiments.segmentation11_topology_perturbation_matrix import audit_topology_perturbation_matrix

def main():
    result=audit_topology_perturbation_matrix()
    out=Path("experiments/results")
    out.mkdir(parents=True,exist_ok=True)
    (out/"seg11_topology_perturbation_matrix_02.json").write_text(
        json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8"
    )
    lines=[
        "# SEGMENTATION-11 Topology Perturbation Matrix — Development Run 02","",
        "**Evidence:** project-authored controlled factorial fixture; not a natural-language corpus.","",
        f"Factors: {result['design']['factor_count']}; factorial cases: {result['design']['case_count']}; "
        f"one-factor contrasts: {result['design']['contrast_count']}; pairwise interaction checks: "
        f"{result['design']['pairwise_interaction_count']}.","",
        "| Factor | Contrasts | Topology changed | Root-event count changed | Source-node count changed |",
        "|---|---:|---:|---:|---:|",
    ]
    for factor in result["design"]["factors"]:
        xs=[x for x in result["one_factor_contrasts"] if x["factor"]==factor]
        lines.append(
            f"| {factor} | {len(xs)} | {sum(x['relation_topology_changed'] for x in xs)} | "
            f"{sum(x['independent_root_count_changed'] for x in xs)} | "
            f"{sum(x['independent_source_count_changed'] for x in xs)} |"
        )
    lines += ["","## Pairwise interaction checks","","| Factor pair | Checks | Interactions detected |","|---|---:|---:|"]
    pairs=[]
    for item in result["pairwise_interactions"]:
        pair=(item["factor_a"],item["factor_b"])
        if pair not in pairs:
            pairs.append(pair)
    for a,b in pairs:
        xs=[x for x in result["pairwise_interactions"] if (x["factor_a"],x["factor_b"])==(a,b)]
        detected=sum(x["interaction_detected"] for x in xs)
        lines.append(f"| {a} × {b} | {len(xs)} | {detected} |")
    lines += ["","## Independent evidence decomposition","","| Event lineage | Root source relation | Cases | Root events | Source nodes |","|---|---|---:|---:|---:|"]
    for lineage in ("SHARED_ROOT","INDEPENDENT_ROOTS"):
        for source_mode in ("SAME_SOURCE","DISTINCT_SOURCES"):
            xs=[x for x in result["cases"] if x["factors"]["event_lineage"]==lineage and x["factors"]["root_source_diversity"]==source_mode]
            roots=sorted({x["evidence"]["cloud_independent_root_event_count"] for x in xs})
            sources=sorted({x["evidence"]["cloud_independent_source_node_count"] for x in xs})
            lines.append(f"| {lineage} | {source_mode} | {len(xs)} | {', '.join(map(str,roots))} | {', '.join(map(str,sources))} |")
    lines += ["","## Interpretation","",
        "- Observation-content expansion changes topology only when the candidate inventory admits the new candidate.",
        "- Inventory restriction changes the evaluable graph while excluded raw occurrences remain preserved.",
        "- Root-event independence and source-node diversity are separate dimensions: two independent root events may still come from one source node.",
        "- A derived event from a second source node does not add a second independent root source when it descends from an existing root.",
        "- Context changes remain in provenance but do not affect current relation predicates.",
        "- No aggregate score, winner, merge, or segmentation path is produced.",
        "- Authored fixture only; no natural-language validity or P2 claim. No external corpus was downloaded; P2 remains blocked.","",
    ]
    (out/"seg11_topology_perturbation_matrix_02.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({
        "design":result["design"],
        "interaction_counts":{
            f"{a} x {b}":sum(x["factor_a"]==a and x["factor_b"]==b and x["interaction_detected"] for x in result["pairwise_interactions"])
            for a,b in pairs
        },
        "source_lineage_cases":[
            {"event_lineage":x["factors"]["event_lineage"],"root_source_diversity":x["factors"]["root_source_diversity"],
             "root_events":x["evidence"]["cloud_independent_root_event_count"],
             "source_nodes":x["evidence"]["cloud_independent_source_node_count"]}
            for x in result["cases"][:8]
        ],
    },ensure_ascii=False,sort_keys=True))

if __name__=="__main__":
    main()
