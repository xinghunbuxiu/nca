"""Run temporal candidate persistence on a controlled authored fixture."""
import json
from pathlib import Path
from experiments.segmentation11_temporal_candidate_persistence import audit_candidate_temporal_persistence

def fixture():
    return [
      {"occurrence_id":"cloud-1","candidate_id":"cand-cloud-boat","surface":"云舟","observation_id":"obs-01","event_id":"evt-01","source_node_id":"node-A","timestamp":"2026-12-01T09:00:00Z","context":"home"},
      {"occurrence_id":"cloud-copy","candidate_id":"cand-cloud-boat","surface":"云舟","observation_id":"obs-01-copy","event_id":"evt-01","source_node_id":"node-A","timestamp":"2026-12-01T09:05:00Z","context":"forwarded-copy"},
      {"occurrence_id":"cloud-derived","candidate_id":"cand-cloud-boat","surface":"云舟","observation_id":"obs-02","event_id":"evt-02","source_node_id":"node-A","derived_from_event_id":"evt-01","timestamp":"2026-12-02T09:00:00Z","context":"conversation"},
      {"occurrence_id":"cloud-independent","candidate_id":"cand-cloud-boat","surface":"云舟","observation_id":"obs-03","event_id":"evt-03","source_node_id":"node-B","timestamp":"2026-12-03T09:00:00Z","context":"work"},
      {"occurrence_id":"bridge-variant","candidate_id":"cand-cloud-boat","surface":"云舟港","observation_id":"obs-04","event_id":"evt-04","source_node_id":"node-C","timestamp":"2026-12-04T09:00:00Z","context":"work"},
      {"occurrence_id":"bridge-rival","candidate_id":"cand-boat-port","surface":"舟港","observation_id":"obs-04","event_id":"evt-04","source_node_id":"node-C","timestamp":"2026-12-04T09:00:00Z","context":"work"},
      {"occurrence_id":"unknown-lineage","candidate_id":"cand-cloud-boat","surface":"云舟","observation_id":"obs-05","event_id":"evt-05","source_node_id":"node-D","derived_from_event_id":"missing-origin","timestamp":"2026-12-05T09:00:00Z","context":"unknown"},
      {"occurrence_id":"multi-parent-join","candidate_id":"cand-cloud-boat","surface":"云舟","observation_id":"obs-06","event_id":"evt-06","source_node_id":"node-E","derived_from_event_ids":["evt-01","evt-03"],"timestamp":"2026-12-06T09:00:00Z","context":"joined-evidence"},
    ]

def main():
    result=audit_candidate_temporal_persistence(fixture())
    out=Path("experiments/results"); out.mkdir(parents=True,exist_ok=True)
    (out/"seg11_temporal_candidate_persistence_01.json").write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    lines=["# SEGMENTATION-11 Temporal Candidate Persistence — Development Run 01","",
      "**Evidence:** project-authored controlled fixture only.","",
      f"Occurrences: {result['totals']['occurrence_count']}; candidate identities: {result['totals']['candidate_identity_count']}; exact-surface profiles: {result['totals']['exact_surface_profile_count']}.",
      f"Unique events: {result['totals']['unique_event_count']}; independent root events: {result['totals']['independent_root_event_count']}; unresolved events: {result['totals']['unresolved_event_count']}.","",
      "| Candidate ID | Exact surface | Occurrences | Observations | Independent roots | Root sources | Contexts | Persistence class |","|---|---|---:|---:|---:|---:|---:|---|"]
    for p in result["surface_profiles"]:
        lines.append(f"| {p['candidate_id']} | {p['surface']} | {p['occurrence_count']} | {p['observation_count']} | {p['independent_root_event_count']} | {p['independent_root_source_node_count']} | {p['context_count']} | {p['persistence_class']} |")
    lines += ["","- Exact surface and candidate identity are separate; no semantic equivalence is inferred.",
      "- Copies and derived events do not create independent roots; multi-parent lineage retains all distinct roots.",
      "- Context and time are preserved as provenance, not interpreted as meaning change.",
      "- Surface variants and competing candidate IDs remain separate; no winner is selected.",
      "- Authored fixture only. No natural-language corpus downloaded; P2 remains blocked.",""]
    (out/"seg11_temporal_candidate_persistence_01.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"totals":result["totals"],"surface_profiles":result["surface_profiles"]},ensure_ascii=False,sort_keys=True))

if __name__=="__main__": main()
