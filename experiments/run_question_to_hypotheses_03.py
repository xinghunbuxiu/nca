"""Controlled held-out challenge experiment for structural hypotheses."""
import json

from nca.article_learning import ArticleLearningSession
from nca.cognition import Observation
from nca.question_generation import generate_research_questions
from nca.structural_hypothesis_generation import generate_structural_hypotheses
from nca.heldout_hypothesis_evaluation import (
    evaluate_structural_hypotheses_on_heldout, heldout_evaluation_to_dict,
)

# Split is explicit. Held-out texts are not passed to article analysis,
# question generation, or hypothesis generation.
training = ArticleLearningSession()
training.add_article(Observation("train-a", "甲苹果乙。甲苹果乙。", "train-source-a"))
training.add_article(Observation("train-b", "丙苹果丁。丙苹果丁。", "train-source-b"))
training_analysis = training.analyze()
candidate = next(item for item in training_analysis.candidates if item.value == "苹果")
question = next(
    item for item in generate_research_questions(candidate, training_analysis)
    if item.question_kind == "CROSS_SOURCE_CONTEXT_REPLICATION"
)
hypothesis_set = generate_structural_hypotheses(question)

heldout = (
    Observation("heldout-match", "甲苹果乙。", "heldout-source-c"),
    Observation("heldout-challenge", "甲苹果戊。", "heldout-source-d"),
    Observation("heldout-unknown", "没有苹果以外的目标。", "heldout-source-e"),
)
result = evaluate_structural_hypotheses_on_heldout(hypothesis_set, heldout)
payload = {
    "split": {
        "training_observation_ids": ["train-a", "train-b"],
        "heldout_observation_ids": [item.observation_id for item in heldout],
        "training_sources": ["train-source-a", "train-source-b"],
        "heldout_sources": [item.source_id for item in heldout],
        "heldout_passed_to_generator": False,
    },
    "generated_hypothesis_count": len(hypothesis_set.proposals),
    "evaluation": heldout_evaluation_to_dict(result),
    "claims": {
        "semantic_understanding": False,
        "truth_verified": False,
        "open_domain_generalization": False,
    },
}
print(json.dumps(payload, ensure_ascii=False, indent=2))
