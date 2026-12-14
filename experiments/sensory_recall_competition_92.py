"""Controlled experiment for prototype 92 memory competition."""
import json
from nca.sensory_associative_recall import AssociativeRecallCandidate, SensoryAssociativeRecall
from nca.sensory_recall_competition import CandidateRelation, CandidateRelationType, analyze_recall_competition

def run_experiment():
    cases = {
        "clear_advantage": (("rain", .91), ("lamp", .32)),
        "near_tie": (("rain", .82), ("window", .80)),
        "co_activated": (("rain", .82), ("window", .80)),
        "conflict": (("rain", .82), ("desert", .80)),
        "no_candidate": (),
    }
    output = {}
    for name, rows in cases.items():
        recall = SensoryAssociativeRecall(12, ("touch:rough",), ("color:dark",),
            tuple(AssociativeRecallCandidate(e, s, .75, (), ("color:dark",), (f"frame-{e}",))
                  for e, s in rows))
        rels = ()
        if name == "co_activated":
            rels = (CandidateRelation("rain", "window", CandidateRelationType.SUPPORTS,
                                     ("observed-cooccurrence-1",)),)
        if name == "conflict":
            rels = (CandidateRelation("rain", "desert", CandidateRelationType.CONFLICTS,
                                     ("explicit-contrast-1",)),)
        result = analyze_recall_competition(recall, rels, dominance_margin=.15)
        output[name] = {"status": result.status.value, "top_score_gap": result.top_score_gap,
            "candidates": [{"event_id": x.event_id, "score": round(x.retrieval_score, 4),
                "relative_score": round(x.relative_score, 4), "rank": x.rank,
                "source_frame_ids": list(x.source_frame_ids)} for x in result.candidates],
            "support_relations": len(result.support_relations),
            "conflict_relations": len(result.conflict_relations),
            "unresolved_relation_pairs": [list(x) for x in result.unresolved_relation_pairs]}
    return {"experiment": "NCA prototype 92 memory candidate competition",
        "parameters": {"dominance_margin": .15, "minimum_candidate_score": 0.0},
        "cases": output,
        "interpretation": "Retrieval activation is not memory truth or current-world fact."}

if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True))
