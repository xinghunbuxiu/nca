"""Held-out structural transfer diagnostic; authored fixtures only."""
import json
from pathlib import Path
from nca.relation_frame_learner import RelationFrameLearner

TRAIN = {
    "tr1": "狗咬人",
    "tr2": "猫咬狗",
    "tr3": "狼咬羊",
    "tr4": "小明吃苹果",
    "tr5": "小红吃香蕉",
}
HELD_OUT = {
    "ho1": "阿青吃梨",
    "ho2": "小黑咬兔子",
    "ho3": "人咬狗",
    "ho4": "苹果吃小明",
}
TRAIN_ARGUMENTS = ("狗", "人", "猫", "狼", "羊", "小明", "苹果", "小红", "香蕉")
HELD_OUT_ARGUMENTS = ("阿青", "梨", "小黑", "兔子")


def run():
    learner = RelationFrameLearner()
    fit = learner.fit(TRAIN, predicates=("咬", "吃"), arguments=TRAIN_ARGUMENTS)
    results = []
    for oid, sentence in HELD_OUT.items():
        extra = tuple(x for x in HELD_OUT_ARGUMENTS + ("人", "狗", "苹果", "小明") if x in sentence)
        result = learner.analyze(oid, sentence, additional_arguments=extra)
        traces = result["traces"]
        results.append({
            "observation_id": oid,
            "sentence": sentence,
            "trace_count": len(traces),
            "ordered_pairs": [
                [x["left_argument"]["surface"], x["predicate"], x["right_argument"]["surface"]]
                for x in traces
            ],
            "role_interpretation": result["diagnostics"]["role_interpretation"],
        })
    total = len(HELD_OUT)
    covered = sum(x["trace_count"] > 0 for x in results)
    reversed_pair = results[2]["ordered_pairs"] == [["人", "咬", "狗"]]
    reversed_surface_order = results[3]["ordered_pairs"] == [["苹果", "吃", "小明"]]
    return {
        "experiment": "RELATION-FRAME-LEARNER-01",
        "evidence_class": "AUTHORED_HELD_OUT_STRUCTURAL_DIAGNOSTIC_ONLY",
        "training": {"fit": fit, "observations": TRAIN},
        "held_out": results,
        "metrics": {
            "held_out_observations": total,
            "held_out_trace_coverage": covered / total if total else 0.0,
            "held_out_trace_coverage_numerator": covered,
            "held_out_trace_coverage_denominator": total,
            "reverse_argument_order_preserved": reversed_pair,
            "unseen_entity_substitution_preserved": results[0]["ordered_pairs"] == [["阿青", "吃", "梨"]],
        },
        "limitations": [
            "This extracts nearest candidate mentions around a supplied predicate; it is not autonomous parsing.",
            "Left/right position is preserved, but agent/patient roles are deliberately not inferred.",
            "The held-out fixtures are authored and tiny; coverage is not semantic accuracy.",
            "Ba-construction, passive voice, coordination, ellipsis, coreference, and long-distance dependencies are not handled.",
            "The argument candidate inventory is supplied, including held-out names at evaluation time.",
        ],
    }


def main():
    result = run()
    path = Path("experiments/results/relation_frame_learner_01.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result["metrics"], ensure_ascii=False, sort_keys=True))
    print(f"result: {path}")


if __name__ == "__main__":
    main()
