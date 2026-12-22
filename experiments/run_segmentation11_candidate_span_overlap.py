"""Emit a controlled cross-candidate span-overlap report."""
import json
from pathlib import Path
from experiments.segmentation11_candidate_span_overlap import audit_candidate_span_overlaps

def main():
    rows=[
      {"occurrence_id":"o1","candidate_id":"cand-A","event_id":"event-1","source_node_id":"source-1","source_text_snapshot":"甲😀乙丙丁戊","span":{"coordinate_system":"UNICODE_CODEPOINT","start":0,"end":3}},
      {"occurrence_id":"o2","candidate_id":"cand-B","event_id":"event-1","source_node_id":"source-1","source_text_snapshot":"甲😀乙丙丁戊","span":{"coordinate_system":"UNICODE_CODEPOINT","start":2,"end":5}},
      {"occurrence_id":"o3","candidate_id":"cand-C","event_id":"event-1","source_node_id":"source-1","source_text_snapshot":"甲😀乙丙丁戊","span":{"coordinate_system":"UNICODE_CODEPOINT","start":1,"end":4}},
      {"occurrence_id":"o4","candidate_id":"cand-D","event_id":"event-2","source_node_id":"source-2","source_text_snapshot":"甲😀乙丙丁戊","span":{"coordinate_system":"UNICODE_CODEPOINT","start":0,"end":3}}
    ]
    result=audit_candidate_span_overlaps(rows)
    out=Path("experiments/results");out.mkdir(parents=True,exist_ok=True)
    (out/"seg11_candidate_span_overlap_01.json").write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    report=["# SEGMENTATION-11 Candidate Span Overlap — Results 01","","**Evidence class:** project-authored controlled fixture only.","",
            "- Occurrences: "+str(result["totals"]["occurrence_count"]),
            "- Candidate identities: "+str(result["totals"]["candidate_count"]),
            "- Event identities: "+str(result["totals"]["event_identity_count"]),
            "- Cross-candidate overlap pairs: "+str(result["totals"]["overlap_pair_count"]),"",
            "| Left candidate | Right candidate | Relation | Intersection | Surface |","|---|---|---|---|---|"]
    for p in result["overlap_pairs"]:
        report.append("| "+p["left_candidate_id"]+" | "+p["right_candidate_id"]+" | "+p["relation"]+" | "+str(p["intersection_span"])+" | "+p["intersection_surface"]+" |")
    report += ["","Overlapping candidates remain distinct hypotheses. Pairwise overlap is a structural relation, not duplicate evidence and not a reason to merge candidate identities. Records from different event/source/snapshot groups are not compared.","","Controlled fixture only; no claim about linguistic validity or independent evidence. P2 remains blocked; no natural-language corpus was downloaded.",""]
    (out/"seg11_candidate_span_overlap_01.md").write_text("\n".join(report),encoding="utf-8")
    print(json.dumps({"totals":result["totals"],"invariants":result["invariants"]},sort_keys=True))
if __name__=="__main__":main()
