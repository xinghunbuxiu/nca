"""Run a deterministic smoke evaluation of the NCA lexical memory baseline."""
from __future__ import annotations

import json
from pathlib import Path

from nca.lexical_learning import LexiconLearner


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    learner = LexiconLearner()
    counts = learner.learn(root / "data" / "lexicon" / "starter_zh_en.json")
    checks = [
        learner.lookup("火车", "zh")["translation"] == "train",
        learner.lookup("train", "en")["translation"] == "火车",
        "火山" in learner.words_using_character("火")["words"],
        learner.spell_english("student")["letters"] == list("student"),
        learner.lookup("不存在的词", "zh")["status"] == "UNKNOWN",
    ]
    report = {
        "experiment": "NCA-3.0-LEXICON-01",
        "classification": "curated bilingual lexical memory baseline; not autonomous language learning",
        "counts": counts,
        "checks": {"passed": sum(checks), "total": len(checks)},
        "all_passed": all(checks),
        "limitations": [
            "The lexicon is small and manually curated.",
            "Lookup, spelling, and character-to-word relations are retrieval over supplied entries.",
            "No open-vocabulary segmentation, pronunciation, grammar induction, or autonomous semantic discovery is implemented."
        ],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
