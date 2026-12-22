"""Run authored context-stratified network projection fixture."""
import json
from pathlib import Path
from experiments.segmentation11_context_stratified_network import audit_context_stratified_network

def fixture():
    base=[]
    def add(oid,cid,surface,start,end,obs,event,source,timestamp,context):
        base.append({"occurrence_id":oid,"candidate_id":cid,"surface":surface,"start":start,"end":end,
            "observation_id":obs,"event_id":event,"source_node_id":source,"timestamp":timestamp,"context":context})
    add("a-overlap","cloud-boat","云舟",0,2,"obs-a","evt-a","node-a","2026-12-01T09:00:00Z","conversation")
    add("b-overlap","boat-harbor","舟港",1,3,"obs-a","evt-a","node-a","2026-12-01T09:00:00Z","conversation")
    add("c-repeat","cloud-boat","云舟",0,2,"obs-b","evt-b","node-b","2026-12-02T09:00:00Z","document")
    add("d-repeat","cloud-boat","云舟",0,2,"obs-c","evt-c","node-c","2026-12-03T09:00:00Z","meeting")
    add("e-rival","stone-a","青石桥",0,3,"obs-d","evt-d","node-d","2026-12-04T09:00:00Z","conversation")
    add("f-rival","stone-b","青石桥",0,3,"obs-d","evt-d","node-d","2026-12-04T09:00:00Z","conversation")
    add("g-sub","green-stone","青石",0,2,"obs-e","evt-e","node-e","2026-12-05T09:00:00Z","document")
    add("h-sub","stone-bridge","青石桥",0,3,"obs-f","evt-f","node-f","2026-12-06T09:00:00Z","meeting")
    return base

def main():
    result=audit_context_stratified_network(fixture())
    out=Path("experiments/results"); out.mkdir(parents=True,exist_ok=True)
    (out/"seg11_context_stratified_network_01.json").write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\\n",encoding="utf-8")
    c=result["comparison"]
    lines=["# SEG-11 Context-Stratified Network — Run 01","","Evidence: project-authored controlled fixture only.","",
        "Pooled occurrences: "+str(result["pooled_network"]["occurrence_count"]),
        "Pooled edges: "+str(result["pooled_network"]["edge_count"]),
        "Context views: "+str(len(result["context_views"])),
        "Within-context union signatures: "+str(c["within_context_union_signature_count"]),
        "Cross-context-only signatures: "+str(c["cross_context_only_signature_count"]),"",
        "## Cross-context-only relations",""]
    for item in c["cross_context_only_relations"]:
        lines.append("- "+item["relation"]+": "+item["source_occurrence_id"]+" ("+item["source_context"]+") -> "+item["target_occurrence_id"]+" ("+item["target_context"]+").")
    lines += ["","## Interpretation boundary","","A pooled edge spanning contexts is absent from each single-context view by construction; this is not structural disappearance. Context is a projection key, not semantic truth. Occurrences and provenance are preserved. No winner, merge, or segmentation path is produced.","", "Synthetic fixture only; no natural-language validity claim. P2 remains blocked.",""]
    (out/"seg11_context_stratified_network_01.md").write_text("\\n".join(lines),encoding="utf-8")
    print(json.dumps({"pooled_occurrences":result["pooled_network"]["occurrence_count"],"pooled_edges":result["pooled_network"]["edge_count"],"contexts":len(result["context_views"]),"within_context_union":c["within_context_union_signature_count"],"cross_context_only":c["cross_context_only_signature_count"]},sort_keys=True))

if __name__=="__main__": main()
