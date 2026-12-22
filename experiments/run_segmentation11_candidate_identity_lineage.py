"""Run controlled candidate identity split/merge lineage fixture."""
import json
from pathlib import Path
from experiments.segmentation11_candidate_identity_lineage import audit_candidate_identity_lineage

def main():
 rows=[
 {"occurrence_id":"o1","candidate_id":"cand-A","observation_id":"obs-1","event_id":"root-1","source_node_id":"source-1","timestamp":"2026-12-01T00:00:00Z","context":"initial"},
 {"occurrence_id":"o2","candidate_id":"cand-B","observation_id":"obs-2","event_id":"root-2","source_node_id":"source-2","timestamp":"2026-12-02T00:00:00Z","context":"initial"},
 {"occurrence_id":"o3","candidate_id":"cand-A-left","observation_id":"obs-3","event_id":"derived-1","source_node_id":"source-copy","derived_from_event_id":"root-1","timestamp":"2026-12-03T00:00:00Z","context":"split-left"}]
 transitions=[
 {"transition_id":"split-A","kind":"SPLIT","from_candidate_ids":["cand-A"],"to_candidate_ids":["cand-A-left","cand-A-right"],"timestamp":"2026-12-03T01:00:00Z","context":"structural split"},
 {"transition_id":"merge-B","kind":"MERGE","from_candidate_ids":["cand-A-left","cand-B"],"to_candidate_ids":["cand-merged"],"timestamp":"2026-12-04T01:00:00Z","context":"structural merge"}]
 result=audit_candidate_identity_lineage(rows,transitions);out=Path("experiments/results");out.mkdir(parents=True,exist_ok=True)
 (out/"seg11_candidate_identity_lineage_01.json").write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
 lines=["# SEGMENTATION-11 Candidate Identity Lineage — Results 01","","**Evidence class:** project-authored controlled fixture only.","",f"- Occurrences preserved: {result['totals']['occurrence_count']}",f"- Candidate identities: {result['totals']['candidate_identity_count']}",f"- Explicit transitions: {result['totals']['transition_count']}",f"- Splits: {result['totals']['split_count']}",f"- Merges: {result['totals']['merge_count']}",f"- Independent root events: {result['totals']['independent_root_event_count']}","","| Historical occurrence | Original candidate | Reachable later identities |","|---|---|---|"]
 for r in result["occurrence_trace"]:lines.append(f"| {r['occurrence_id']} | {r['original_candidate_id']} | {', '.join(r['reachable_later_candidate_ids']) or '—'} |")
 lines += ["","Historical occurrence ownership is immutable. Split and merge transitions create identity relationships, not additional occurrences or independent evidence. Event lineage is resolved independently. Cycles and malformed transition cardinalities are rejected.","","Controlled fixture only; no candidate quality, wordhood, semantic validity, or segmentation accuracy claim. P2 remains blocked; no natural-language corpus was downloaded.",""]
 (out/"seg11_candidate_identity_lineage_01.md").write_text("\n".join(lines),encoding="utf-8")
 print(json.dumps({"totals":result["totals"],"invariants":result["invariants"]},sort_keys=True))
if __name__=="__main__":main()
