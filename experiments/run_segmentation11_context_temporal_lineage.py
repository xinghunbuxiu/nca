"""Run authored joint context/temporal/lineage audit fixture."""
import json
from pathlib import Path
from experiments.segmentation11_context_temporal_lineage import audit_context_temporal_lineage

def fixture():
    rows=[]
    def add(oid,cid,surface,start,end,obs,ts,ctx,event,source,parent=None):
        r={"occurrence_id":oid,"candidate_id":cid,"surface":surface,"start":start,"end":end,
           "observation_id":obs,"timestamp":ts,"context":ctx,"event_id":event,"source_node_id":source}
        if parent: r["derived_from_event_id"]=parent
        rows.append(r)
    add("a1","cloud","云舟",0,2,"o1","2026-12-01T09:00:00Z","chat","e1","s1")
    add("b1","port","舟港",1,3,"o1","2026-12-01T09:00:00Z","chat","e1","s1")
    add("a2","cloud","云舟",0,2,"o2","2026-12-02T09:00:00Z","document","e1","s1")
    add("b2","port","舟港",1,3,"o2","2026-12-02T09:00:00Z","document","e2","s2","e1")
    add("a3","cloud","云舟",0,2,"o3","2026-12-03T09:00:00Z","meeting","e3","s3")
    add("b3","port","舟港",1,3,"o3","2026-12-03T09:00:00Z","meeting","e3","s3")
    add("c4","stone","青石桥",0,3,"o4","2026-12-04T09:00:00Z","chat","e4","s4")
    return rows

def main():
    result=audit_context_temporal_lineage(fixture())
    out=Path("experiments/results"); out.mkdir(parents=True,exist_ok=True)
    (out/"seg11_context_temporal_lineage_01.json").write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    ev=result["independent_evidence"]["totals"]
    lines=["# SEG-11 Context + Temporal + Lineage Audit — Run 01","","Evidence: project-authored controlled fixture only.","",
      f"Occurrences: {ev['occurrence_count']}; unique events: {ev['unique_event_count']}; independent roots: {ev['independent_root_event_count']}; unresolved events: {ev['unresolved_event_count']}.","",
      "| Observation | Contexts | Pooled edges | Within-context union | Cross-context-only |","|---|---|---:|---:|---:|"]
    for v in result["observation_context_views"]:
        lines.append(f"| {v['observation_id']} | {' , '.join(v['context_ids'])} | {v['pooled_edge_count']} | {v['within_context_union_signature_count']} | {v['cross_context_only_signature_count']} |")
    lines += ["","## Context timelines",""]
    for t in result["relation_context_timelines"]:
        lines.append(f"- {t['relation']} / {t['source_surface']} → {t['target_surface']}: "+ "; ".join(x["observation_id"]+":"+ ",".join(x["contexts"])+ " ("+x["state"]+")" for x in t["observations"]))
    lines += ["","## Interpretation boundary","","Temporal recurrence, context changes, and event independence are reported as separate dimensions. A repeated event ID does not become a new root merely because it appears in another observation or source record. Derived events inherit root support through lineage. Local context absence is not structural disappearance. No winner, merge, or segmentation path is produced.","","Synthetic fixture only; no linguistic or semantic validity claim. No external corpus downloaded; P2 remains blocked.",""]
    (out/"seg11_context_temporal_lineage_01.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"evidence_totals":ev,"context_view_count":len(result["observation_context_views"]),"relation_context_timeline_count":len(result["relation_context_timelines"])},ensure_ascii=False,sort_keys=True))

if __name__=="__main__": main()
