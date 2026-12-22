"""Run controlled candidate/span provenance lineage audit."""
import json
from pathlib import Path
from experiments.segmentation11_candidate_span_lineage import audit_candidate_span_lineage

def main():
    rows = [
        {"occurrence_id":"o1","candidate_id":"cand-A","event_id":"root-1","source_node_id":"source-1","timestamp":"2026-12-01T00:00:00Z","context":{"channel":"fixture-A"},"source_text_snapshot":"新😀云舟旧","span":{"coordinate_system":"UNICODE_CODEPOINT","start":1,"end":4}},
        {"occurrence_id":"o2","candidate_id":"cand-B","event_id":"root-2","source_node_id":"source-2","timestamp":"2026-12-02T00:00:00Z","context":{"channel":"fixture-B"},"source_text_snapshot":"青石😀新桥","span":{"coordinate_system":"UNICODE_CODEPOINT","start":0,"end":3}}
    ]
    transitions = [
        {"transition_id":"split-A","kind":"SPLIT","from_candidate_ids":["cand-A"],"to_candidate_ids":["cand-A-left","cand-A-right"]},
        {"transition_id":"merge","kind":"MERGE","from_candidate_ids":["cand-A-left","cand-B"],"to_candidate_ids":["cand-merged"]}
    ]
    mappings = [{"occurrence_id":"o1","target_candidate_id":"cand-A-left","start":1,"end":2},
                {"occurrence_id":"o1","target_candidate_id":"cand-A-right","start":2,"end":4}]
    result = audit_candidate_span_lineage(rows, transitions, mappings)
    out=Path("experiments/results");out.mkdir(parents=True,exist_ok=True)
    (out/"seg11_candidate_span_lineage_01.json").write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\\n",encoding="utf-8")
    report=["# SEGMENTATION-11 Candidate / Span Lineage — Results 01","","**Evidence class:** project-authored controlled fixture only.","","- Occurrences: "+str(result["totals"]["occurrence_count"]),"- Candidate transitions: "+str(result["totals"]["transition_count"]),"- Explicit subspan mappings: "+str(result["totals"]["span_mapping_count"]),"- Coordinate system: UNICODE_CODEPOINT (zero-based, half-open)","","| Occurrence | Candidate owner | Span | Surface |","|---|---|---|---|"]
    for r in result["occurrence_trace"]: report.append("| "+r["occurrence_id"]+" | "+r["original_candidate_id"]+" | "+str(r["span"]["start"])+":"+str(r["span"]["end"])+" | "+r["surface"]+" |")
    report += ["","The source snapshot, original span, event/source identity, timestamp and context remain attached to the historical occurrence. Split mappings are explicit subspans; they do not create copied occurrences. Merge retains separate source records and does not fabricate a combined span.","","Controlled fixture only. This validates provenance mechanics, not linguistic boundaries or segmentation quality. P2 remains blocked; no natural-language corpus was downloaded.",""]
    (out/"seg11_candidate_span_lineage_01.md").write_text("\\n".join(report),encoding="utf-8")
    print(json.dumps({"totals":result["totals"],"invariants":result["invariants"]},sort_keys=True))
if __name__=="__main__": main()
