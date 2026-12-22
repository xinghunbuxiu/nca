"""Run expanded adversarial lineage-accounting fixtures."""
import json
from pathlib import Path
from experiments.segmentation11_evidence_accounting import account_independent_evidence

def r(o,e,s,p=None):
    x={"occurrence_id":o,"candidate_id":"candidate-A","observation_id":o,"event_id":e,"source_node_id":s}
    if p is not None: x["derived_from_event_ids"]=p
    return x

def main():
    cases={
      "known_root_plus_missing_parent":[r("1","A","sa"),r("2","B","sb",["A","missing"])],
      "conflict_descendant":[r("1","A","sa"),r("2","B","sb"),r("3","C","sc",["A"]),r("4","C","sc",["B"]),r("5","D","sd",["C"])],
      "root_merged_with_cycle":[r("1","A","sa"),r("2","B","sb",["C"]),r("3","C","sc",["B"]),r("4","D","sd",["A","B"])],
      "two_disjoint_cycles":[r("1","A","sa",["B"]),r("2","B","sb",["A"]),r("3","C","sc",["D"]),r("4","D","sd",["C"]),r("5","E","se")],
      "conflict_plus_missing_descendant":[r("1","A","sa"),r("2","B","sb"),r("3","C","sc",["A"]),r("4","C","sc",["B"]),r("5","D","sd",["C","missing"])],\n      "same_root_occurrence_replay":[r("1","A","sa"),r("2","A","sa")],\n      "cycle_occurrence_provenance":[r("1","X","sx",["Y"]),r("2","Y","sy",["X"])]
    }
    out={k:account_independent_evidence(v) for k,v in cases.items()}
    checks={
      "known_root_retained":out["known_root_plus_missing_parent"]["event_lineage"]["B"]["root_event_ids"]==["A"],
      "missing_parent_partial":out["known_root_plus_missing_parent"]["event_lineage"]["B"]["status"]=="PARTIALLY_UNRESOLVED_LINEAGE",
      "conflict_propagates":out["conflict_descendant"]["event_lineage"]["D"]["status"]=="PARTIALLY_UNRESOLVED_LINEAGE",
      "cycle_merge_partial":out["root_merged_with_cycle"]["event_lineage"]["D"]["root_event_ids"]==["A"] and out["root_merged_with_cycle"]["event_lineage"]["D"]["status"]=="PARTIALLY_UNRESOLVED_LINEAGE",
      "disjoint_cycles_isolated":out["two_disjoint_cycles"]["totals"]["cyclic_event_count"]==4 and out["two_disjoint_cycles"]["totals"]["independent_root_event_count"]==1,
      "conflict_missing_not_promoted":out["conflict_plus_missing_descendant"]["event_lineage"]["D"]["root_event_ids"]==[],\n      "same_event_replay_not_extra_root":out["same_root_occurrence_replay"]["candidate_support"]["candidate-A"]["occurrence_count"]==2 and out["same_root_occurrence_replay"]["candidate_support"]["candidate-A"]["independent_root_event_count"]==1,\n      "cycle_sources_not_root_sources":out["cycle_occurrence_provenance"]["candidate_support"]["candidate-A"]["observed_source_node_ids"]==["sx","sy"] and out["cycle_occurrence_provenance"]["candidate_support"]["candidate-A"]["independent_source_node_ids"]==[]
    }
    payload={"schema":"NCA-SEG11-LINEAGE-EDGE-ADJUDICATION-03","evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE","cases":{k:{"root_event_ids":v["candidate_support"]["candidate-A"]["independent_root_event_ids"],"root_source_node_ids":v["candidate_support"]["candidate-A"]["independent_source_node_ids"],"observed_source_node_ids":v["candidate_support"]["candidate-A"]["observed_source_node_ids"],"unresolved_event_ids":v["candidate_support"]["candidate-A"]["unresolved_event_ids"],"statuses":{e:z["status"] for e,z in v["event_lineage"].items()},"cyclic_event_count":v["totals"]["cyclic_event_count"]} for k,v in out.items()},"checks":checks,"all_checks_pass":all(checks.values()),"claim_boundary":"CONTROLLED_LINEAGE_ACCOUNTING_STRESS_ONLY_NOT_NATURAL_LANGUAGE_VALIDATION"}
    p=Path("experiments/results"); p.mkdir(parents=True,exist_ok=True)
    (p/"seg11_lineage_edge_adjudication_01.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# SEG-11 Lineage Edge Adjudication — Results 03","","Project-authored controlled fixtures only.","","| Scenario | Roots | Unresolved | Cycles |","|---|---:|---:|---:|"]
    for k,v in payload["cases"].items(): lines.append(f"| {k} | {len(v['root_event_ids'])} | {len(v['unresolved_event_ids'])} | {v['cyclic_event_count']} |")
    lines += ["","## Findings","","- Known roots remain visible when another parent is missing; the child remains partially unresolved.","- Conflicting declarations propagate unresolved status to descendants and never promote them to roots.","- A merge of a valid root and a cyclic component retains the known root but remains partially unresolved.","- Disjoint cycles are counted independently and do not contaminate an unrelated valid root.\n- Replayed occurrences and cycle source provenance remain archived without becoming independent roots or root sources.","","These are accounting invariants over controlled fixtures, not linguistic validation, segmentation accuracy, or P2 evidence.",""]
    (p/"seg11_lineage_edge_adjudication_01.md").write_text("\n".join(lines),encoding="utf-8")
    if not payload["all_checks_pass"]: raise SystemExit("lineage adjudication failed")

if __name__=="__main__": main()
