"""Repeated-pair self-supervised construction alignment; authored diagnostic."""
import json
from pathlib import Path
from nca.construction_alignment_learner import ConstructionAlignmentLearner

TRAIN = {
    "svo1": "小明吃苹果", "ba1": "小明把苹果吃了", "bei1": "苹果被小明吃了",
    "svo2": "小红吃香蕉", "ba2": "小红把香蕉吃了", "bei2": "香蕉被小红吃了",
}
ARGS = ("小明", "苹果", "小红", "香蕉")


def run():
    learner = ConstructionAlignmentLearner(min_alignment_pairs=2)
    fit = learner.fit(TRAIN, predicates=("吃",), arguments=ARGS)
    held = {
        "new_ba": ("阿青把梨吃了", ("阿青", "梨")),
        "new_bei": ("梨被阿青吃了", ("阿青", "梨")),
        "unseen_marker": ("梨让阿青吃了", ("阿青", "梨")),
        "reverse_svo": ("梨吃阿青", ("阿青", "梨")),
    }
    results = []
    for oid, (sentence, args) in held.items():
        result = learner.analyze(oid, sentence, additional_arguments=args)
        frame = result["frames"][0] if result["frames"] else None
        results.append({
            "id": oid, "sentence": sentence,
            "alignment_status": frame["alignment_status"] if frame else "NO_FRAME",
            "canonical_argument_order": frame["canonical_argument_order"] if frame else None,
            "signature": frame["observation"]["signature"] if frame else None,
        })
    aligned = sum(x["alignment_status"] == "ALIGNED" for x in results)
    expected = {
        "new_ba": ["阿青", "梨"],
        "new_bei": ["阿青", "梨"],
        "unseen_marker": None,
        "reverse_svo": ["梨", "阿青"],
    }
    correct = sum(x["canonical_argument_order"] == expected[x["id"]] for x in results)
    return {
        "experiment": "CONSTRUCTION-ALIGNMENT-LEARNER-01",
        "evidence_class": "AUTHORED_REPEATED_PAIR_SELF_SUPERVISION_DIAGNOSTIC",
        "fit": fit,
        "held_out": results,
        "metrics": {
            "held_out_cases": len(results),
            "aligned_cases": aligned,
            "expected_alignment_cases": 3,
            "aligned_case_count": aligned,
            "exact_expected_output_count": correct,
            "exact_expected_output_denominator": len(results),
            "ba_transfer": results[0]["canonical_argument_order"] == expected["new_ba"],
            "bei_transfer": results[1]["canonical_argument_order"] == expected["new_bei"],
            "unknown_marker_abstention": results[2]["alignment_status"] == "UNKNOWN_CONSTRUCTION",
            "reverse_svo_preserved": results[3]["canonical_argument_order"] == expected["reverse_svo"],
        },
        "limitations": [
            "The learner bootstraps canonical order from predicate-crossing SVO observations.",
            "Construction signatures preserve the literal inter-argument gap; unseen lexical variants abstain.",
            "Repeated entity-pair identity supplies self-supervision; no agent/patient labels are supplied.",
            "The candidate entity inventory is supplied, including held-out entities at evaluation time.",
            "The experiment is tiny and authored; it is not broad Chinese syntax or sentence understanding.",
        ],
    }


def main():
    result = run()
    path = Path("experiments/results/construction_alignment_learner_01.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result["metrics"], ensure_ascii=False, sort_keys=True))
    print(f"result: {path}")


if __name__ == "__main__":
    main()
