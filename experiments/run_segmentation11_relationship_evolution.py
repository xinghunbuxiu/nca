"""Run relationship evolution audit on an authored temporal fixture."""
import json
from pathlib import Path
from experiments.segmentation11_relationship_evolution import audit_relationship_evolution

def fixture():
    def r(oid,cid,surface,obs,time,start,end,context="fixture"):
        return {"occurrence_id":oid,"candidate_id":cid,"surface":surface,"observation_id":obs,
          "event_id":"event-"+oid,"source_node_id":"source-"+oid,"timestamp":time,"context":context,"start":start,"end":end}
    return [
      r("a1","cand-cloud","云舟","obs-01","2026-12-01T09:00:00Z",0,2),
      r("b1","cand-port","舟港","obs-01","2026-12-01T09:00:00Z",1,3),
      r("x1","cand-wood","木桥","obs-02","2026-12-02T09:00:00Z",0,2),
      r("a3","cand-cloud","云舟","obs-03","2026-12-03T09:00:00Z",0,2),
      r("b3","cand-port","舟港","obs-03","2026-12-03T09:00:00Z",1,3),
      r("a4","cand-cloud","云舟港","obs-04","2026-12-04T09:00:00Z",0,3),
      r("b4","cand-port","舟港","obs-04","2026-12-04T09:00:00Z",2,4),
      r("x5","cand-stone","青石桥","obs-05","2026-12-05T09:00:00Z",0,3),
    ]

def main():
    result=audit_relationship_evolution(fixture())
    out=Path("experiments/results"); out.mkdir(parents=True,exist_ok=True)
    (out/"seg11_relationship_evolution_01.json").write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    lines=["# SEGMENTATION-11 Relationship Evolution — Development Run 01","",
      "**Evidence:** project-authored controlled fixture only.","",
      f"Observation snapshots: {result['totals']['observation_snapshot_count']}; candidate identities: {result['totals']['candidate_identity_count']}; relation signatures: {result['totals']['distinct_relation_signature_count']}; relation observations: {result['totals']['relation_observation_count']}.","",
      "| Relation | Source candidate/surface | Target candidate/surface | Observation | State | Gap observations |","|---|---|---|---|---|---:|"]
    for t in result["relation_transitions"]:
        lines.append(f"| {t['relation']} | {t['source_candidate_id']} / {t['source_surface']} | {t['target_candidate_id']} / {t['target_surface']} | {t['observation_id']} | {t['state']} | {t['gap_observation_count']} |")
    lines += ["","## Interpretation","",
      "- Consecutive recurrence and re-observation after a gap are distinguished.",
      "- A missing relation in the next observed snapshot is recorded as NOT_OBSERVED_IN_NEXT_SNAPSHOT, not as proof of structural disappearance.",
      "- Relation identity retains candidate IDs and exact surfaces; changed surfaces are not silently merged.",
      "- Snapshot timestamps must be explicit-timezone ISO-8601 and unique across observations.",
      "- This audits observed topology only. It does not infer semantic equivalence, linguistic correctness, or a preferred segmentation.",
      "- Authored fixture only; no external natural-language corpus downloaded. P2 remains blocked.",""]
    (out/"seg11_relationship_evolution_01.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"totals":result["totals"],"transitions":result["relation_transitions"]},ensure_ascii=False,sort_keys=True))

if __name__=="__main__": main()
