"""Run SEG-11 factorial topology perturbation audit."""
import json
from pathlib import Path
from experiments.segmentation11_topology_perturbation_matrix import audit_topology_perturbation_matrix

def main():
    result=audit_topology_perturbation_matrix()
    out=Path("experiments/results"); out.mkdir(parents=True,exist_ok=True)
    (out/"seg11_topology_perturbation_matrix_01.json").write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    lines=["# SEGMENTATION-11 Topology Perturbation Matrix — Development Run 01","",
        "**Evidence:** project-authored controlled factorial fixture; not a natural-language corpus.","",
        f"Factors: {result['design']['factor_count']}; factorial cases: {result['design']['case_count']}; one-factor contrasts: {result['design']['contrast_count']}; pairwise interaction checks: {result['design']['pairwise_interaction_count']}.","",
        "| Factor | Contrasts | Topology changed | Independent-root count changed |","|---|---:|---:|---:|"]
    for factor in result["design"]["factors"]:
        xs=[x for x in result["one_factor_contrasts"] if x["factor"]==factor]
        lines.append(f"| {factor} | {len(xs)} | {sum(x['relation_topology_changed'] for x in xs)} | {sum(x['independent_root_count_changed'] for x in xs)} |")
    lines += ["","## Pairwise interaction checks","","| Factor pair | Checks | Interactions detected |","|---|---:|---:|"]
    pairs=[]
    for item in result["pairwise_interactions"]:
        pair=(item["factor_a"],item["factor_b"])
        if pair not in pairs: pairs.append(pair)
    for a,b in pairs:
        xs=[x for x in result["pairwise_interactions"] if (x["factor_a"],x["factor_b"])==(a,b)]
        detected=sum(x["interaction_detected"] for x in xs)
        lines.append(f"| {a} × {b} | {len(xs)} | {detected} |")
    lines += ["","## Independent evidence decomposition","","| Event-lineage mode | Cases | Independent root events | Independent source nodes |","|---|---:|---:|---:|"]
    for mode in ("SHARED_ROOT","INDEPENDENT_ROOTS"):
        cases=[x for x in result["cases"] if x["factors"]["event_lineage"]==mode]
        roots=sorted({x["evidence"]["cloud_independent_root_event_count"] for x in cases})
        sources=sorted({x["evidence"]["cloud_independent_source_node_count"] for x in cases})
        lines.append(f"| {mode} | {len(cases)} | {', '.join(map(str,roots))} | {', '.join(map(str,sources))} |")
    lines += ["","## Interpretation","",
        "- Content expansion adds an occurrence; its topology effect is visible only when inventory admits that candidate.",
        "- Inventory restriction suppresses evaluable relations while preserving excluded raw occurrences.",
        "- Event-lineage changes independent-root accounting without changing the relation graph.",
        "- Context changes remain in provenance but do not affect current relation predicates.",
        "- Topology and evidence remain separate; no aggregate score, winner, merge, or segmentation path is produced.",
        "- Authored fixture only; no natural-language validity or P2 claim. No external corpus was downloaded; P2 remains blocked.",""]
    (out/"seg11_topology_perturbation_matrix_01.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"design":result["design"],"factor_summary":{
        f:{"contrasts":sum(x["factor"]==f for x in result["one_factor_contrasts"]),
           "topology_changed":sum(x["factor"]==f and x["relation_topology_changed"] for x in result["one_factor_contrasts"]),
           "independent_root_count_changed":sum(x["factor"]==f and x["independent_root_count_changed"] for x in result["one_factor_contrasts"])}
        for f in result["design"]["factors"]}},ensure_ascii=False,sort_keys=True))

if __name__=="__main__": main()
