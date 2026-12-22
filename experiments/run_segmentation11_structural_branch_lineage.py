"""Execute authored structural branch-lineage fixtures."""
import json
from pathlib import Path
from experiments.segmentation11_structural_branch_lineage import audit_structural_branch_lineage


def triad(obs,timestamp,ids):
    surfaces={"A":"云舟海港","B":"海港山川","C":"山川湖泊",
              "D":"湖泊星河","E":"星河月湾","F":"月湾天际"}
    return [{"occurrence_id":f"{obs}-{cid}","candidate_id":cid,"surface":surfaces[cid],
             "start":(0,2,4)[i],"end":(4,6,8)[i],"observation_id":obs,
             "event_id":f"event-{obs}","source_node_id":f"source-{obs}",
             "timestamp":timestamp,"context":"fixture"} for i,cid in enumerate(ids)]


def main():
    rows=triad("base","2026-12-20T00:00:00Z",("A","B","C"))
    rows+=triad("split-left","2026-12-21T00:00:00Z",("A","B","D"))
    rows+=triad("split-right","2026-12-21T00:00:00Z",("A","C","E"))
    result=audit_structural_branch_lineage(rows)
    out=Path("experiments/results"); out.mkdir(parents=True,exist_ok=True)
    (out/"seg11_structural_branch_lineage_01.json").write_text(
        json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    t=result["transitions"][0]
    lines=["# SEG-11 Structural Branch Lineage — Results 01","",
           "Evidence: project-authored controlled fixture.","",
           f"- Global snapshots: {result['snapshot_count']}",
           f"- Transition pairs: {result['transition_count']}",
           f"- Pairwise hypotheses: {t['pairwise_hypothesis_count']}",
           f"- Split source motifs: {len(t['split_source_motif_instance_ids'])}",
           f"- Merge target motifs: {len(t['merge_target_motif_instance_ids'])}","",
           "| Classification | Count |","|---|---:|"]
    lines += [f"| {k} | {v} |" for k,v in t["classification_counts"].items()]
    lines += ["","All pairwise hypotheses are retained. Shared candidate identity alone is not "
              "branch continuity. Split/merge labels describe overlap graph degree only. "
              "No natural-language segmentation or semantic correctness is claimed; P2 remains blocked.",""]
    (out/"seg11_structural_branch_lineage_01.md").write_text("\n".join(lines),encoding="utf-8")


if __name__=="__main__": main()
