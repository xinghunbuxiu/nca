"""Run the authored distributional-meaning smoke experiment.

The learner receives only raw texts and opaque candidate surfaces. Pair labels
are held in the evaluator and are used only after vectors have been fitted.
"""
from __future__ import annotations

import json
from pathlib import Path

from nca.distributional_meaning_learner import DistributionalMeaningLearner


CORPUS = {
    "a1": "主人养猫", "a2": "主人养狗",
    "a3": "我照顾猫", "a4": "我照顾狗",
    "a5": "猫需要食物", "a6": "狗需要食物",
    "a7": "猫在家里", "a8": "狗在家里",
    "a9": "猫喜欢玩耍", "a10": "狗喜欢玩耍",
    "b1": "司机驾驶汽车", "b2": "汽车行驶很快",
    "b3": "汽车停在车库", "b4": "我购买汽车",
    "b5": "汽车需要维修", "b6": "汽车耗油",
}
CANDIDATES = ("猫", "狗", "汽车")
EVALUATOR_PAIRS = (
    ("猫", "狗", "same_authored_context_family"),
    ("猫", "汽车", "different_authored_context_family"),
    ("狗", "汽车", "different_authored_context_family"),
)


def run() -> dict:
    learner = DistributionalMeaningLearner(min_occurrences=3, window_radius=3)
    fit_report = learner.fit(CORPUS, CANDIDATES)
    pairs = [
        { "left": left, "right": right, "evaluation_group": group,
          **learner.similarity(left, right) }
        for left, right, group in EVALUATOR_PAIRS
    ]
    positive = [row["similarity"] for row in pairs
                if row["evaluation_group"] == "same_authored_context_family"]
    negative = [row["similarity"] for row in pairs
                if row["evaluation_group"] == "different_authored_context_family"]
    return {
        "experiment": "DISTRIBUTIONAL-MEANING-LEARNER-02",
        "evidence_class": "AUTHORED_SMOKE_FIXTURE_ONLY",
        "input": {
            "observation_count": len(CORPUS),
            "candidate_surfaces": list(CANDIDATES),
            "semantic_labels_passed_to_learner": False,
            "pair_evaluation_labels_passed_to_learner": False,
        },
        "fit": fit_report,
        "pair_results": pairs,
        "diagnostic": {
            "positive_pair_mean_similarity": sum(positive) / len(positive),
            "negative_pair_mean_similarity": sum(negative) / len(negative),
            "positive_minus_negative_gap": (
                sum(positive) / len(positive) - sum(negative) / len(negative)
            ),
            "positive_pairs_ranked_above_all_negative_pairs": (
                min(positive) > max(negative)
            ),
        },
        "limitations": [
            "The fixture was authored to give two surfaces matching contexts.",
            "Contextual similarity is not a synonymy or word-sense oracle.",
            "Offset-aware character windows are represented, but all occurrences of a surface are still collapsed into one vector.",
            "No natural-language, sentence-understanding, or dialogue claim is supported.",
        ],
    }


def main() -> None:
    result = run()
    target = Path("experiments/results/distributional_meaning_learner_02.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result["diagnostic"], ensure_ascii=False, sort_keys=True))
    print(f"result: {target}")


if __name__ == "__main__":
    main()
