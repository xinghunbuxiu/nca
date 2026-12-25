"""No-entity-inventory span proposal diagnostic; authored data only."""
import json
from pathlib import Path
from nca.autonomous_argument_candidate_learner import AutonomousArgumentCandidateLearner

TRAIN = {
    "svo1": "小明吃苹果", "ba1": "小明把苹果吃了", "bei1": "苹果被小明吃了",
    "svo2": "小红吃香蕉", "ba2": "小红把香蕉吃了", "bei2": "香蕉被小红吃了",
}
HELD = {
    "new_ba": ("阿青把梨吃了", [(0, 2, "阿青"), (3, 4, "梨")]),
    "new_bei": ("梨被阿青吃了", [(2, 4, "阿青"), (0, 1, "梨")]),
    "reverse_svo": ("梨吃阿青", [(0, 1, "梨"), (2, 4, "阿青")]),
    "new_noun": ("小黑咬兔子", [(0, 2, "小黑"), (3, 5, "兔子")]),
}


def run():
    learner = AutonomousArgumentCandidateLearner(max_argument_length=3, window_radius=6)
    fit = learner.fit(TRAIN, predicates=("吃",))
    cases = []
    total_gold = total_proposed = total_hit = 0
    for oid, (sentence, gold) in HELD.items():
        # The unseen predicate case deliberately receives a predicate hypothesis
        # from the caller; predicate discovery is a separate unsolved stage.
        predicate = "咬" if "咬" in sentence else "吃"
        result = learner.propose(oid, sentence, predicates=(predicate,), top_k=100)
        proposed = {(x["start"], x["end"], x["surface"]) for x in result["all_candidate_spans"]}
        gold_set = set(gold)
        hit = len(proposed & gold_set)
        total_gold += len(gold_set)
        total_proposed += len(proposed)
        total_hit += hit
        ranked = result["candidates"]
        top8 = {(x["start"], x["end"], x["surface"]) for x in ranked[:8]}
        cases.append({
            "id": oid, "sentence": sentence, "predicate_hypothesis": predicate,
            "gold_span_count": len(gold_set), "candidate_count": len(proposed),
            "gold_span_hits": hit, "gold_spans": [list(x) for x in sorted(gold_set)],
            "top8_gold_hits": len(top8 & gold_set),
        })
    return {
        "experiment": "AUTONOMOUS-ARGUMENT-CANDIDATE-LEARNER-01",
        "evidence_class": "AUTHORED_NO_ENTITY_INVENTORY_DIAGNOSTIC",
        "fit": fit, "held_out": cases,
        "metrics": {
            "held_out_sentences": len(cases), "gold_spans": total_gold,
            "proposed_spans": total_proposed, "gold_span_hits": total_hit,
            "candidate_span_recall": total_hit / total_gold if total_gold else 0.0,
            "candidate_span_precision": total_hit / total_proposed if total_proposed else 0.0,
            "predicate_hypotheses_supplied": True,
            "entity_inventory_supplied": False,
            "top8_gold_hits": sum(x["top8_gold_hits"] for x in cases),
        },
        "limitations": [
            "Predicate hypotheses are still supplied; this is not end-to-end parsing.",
            "All contiguous spans are proposals, not confirmed argument boundaries.",
            "Authored tiny data cannot establish natural-language competence.",
            "No semantic roles, coreference, ellipsis, or sentence meaning are inferred.",
        ],
    }


def main():
    result = run()
    path = Path("experiments/results/autonomous_argument_candidate_learner_01.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result["metrics"], ensure_ascii=False, sort_keys=True))
    print(f"result: {path}")


if __name__ == "__main__":
    main()
