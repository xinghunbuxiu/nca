"""Run the authored multi-generation split/merge fixture."""
import json
from pathlib import Path
from experiments.segmentation11_structural_lineage_generations import audit_structural_lineage_generations
from tests.test_segmentation11_structural_lineage_generations import triad


def main():
    rows=triad("g0","2026-12-01T00:00:00Z")
    rows+=triad("g1a","2026-12-02T00:00:00Z",("A","B","D"),["event-g0"])
    rows+=triad("g1b","2026-12-02T00:00:00Z",("A","C","E"),["event-g0"])
    rows+=triad("g2","2026-12-03T00:00:00Z",("A","E","F"),["event-g1a","event-g1b"])
    rows+=triad("g3","2026-12-04T00:00:00Z",("A","F","B"),["event-g2"])
    result=audit_structural_lineage_generations(rows)
    out=Path("experiments/results"); out.mkdir(parents=True,exist_ok=True)
    (out/"seg11_structural_lineage_generations_01.json").write_text(
        json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# SEG-11 Structural Lineage Generations — Results 01","",
           "Evidence: project-authored controlled fixture.","",
           f"- Global timestamps: {len(result['global_timestamps'])}",
           f"- Motif nodes: {result['motif_node_count']}",
           f"- Candidate-overlap edges: {result['candidate_overlap_edge_count']}",
           f"- Independent root events: {result['evidence_accounting']['independent_root_event_count']}","",
           "| Observation | Predecessors | Possible ancestors | Path count | Root events |",
           "|---|---:|---:|---:|---:|"]
    for node in result["motif_nodes"]:
        lines.append(f"| {node['observation_id']} | {len(node['predecessor_motif_instance_ids'])} | "
                     f"{len(node['possible_ancestor_motif_instance_ids'])} | "
                     f"{node['candidate_overlap_path_count']} | "
                     f"{len(node['independent_root_event_ids'])} |")
    lines += ["","Path counts represent candidate-overlap routes, not independent evidence. "
              "Root-event accounting is performed separately through the event lineage DAG. "
              "No causal branch identity or segmentation correctness is claimed; P2 remains blocked.",""]
    (out/"seg11_structural_lineage_generations_01.md").write_text("\n".join(lines),encoding="utf-8")


if __name__=="__main__": main()
