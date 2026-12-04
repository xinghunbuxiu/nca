"""Cross-expression robustness diagnostic for exact-context hypotheses."""
import json

from nca.article_learning import ArticleLearningSession
from nca.article_context import analyze_article_contexts
from nca.cognition import Observation
from nca.question_generation import generate_research_questions
from nca.structural_hypothesis_generation import generate_structural_hypotheses
from nca.heldout_hypothesis_evaluation import (
    evaluate_structural_hypotheses_on_heldout, heldout_evaluation_to_dict,
)

training = ArticleLearningSession()
training.add_article(Observation.create("train-a", "甲苹果乙。", "train-source-a"))
training.add_article(Observation.create("train-b", "丙苹果丁。", "train-source-b"))
variations = analyze_article_contexts(training.analyze())
question = next(item for item in generate_research_questions(variations) if item.candidate_value == "苹果")
frozen = generate_structural_hypotheses(question)

variants = (
    ("exact", "甲苹果乙。", "heldout-exact"),
    ("punctuation", "甲，苹果，乙。", "heldout-punctuation"),
    ("spacing", "甲 苹果 乙。", "heldout-spacing"),
    ("modifier", "甲的苹果乙。", "heldout-modifier"),
)
results = []
for name, content, source in variants:
    observation = Observation.create("heldout-" + name, content, source)
    result = evaluate_structural_hypotheses_on_heldout(frozen, [observation])
    results.append({
        "variant": name,
        "content": content,
        "hypothesis_statuses": [item.status for item in result.hypothesis_results],
        "unknown_count": sum(item.status == "UNKNOWN" for item in result.hypothesis_results),
        "support_count": sum(item.status == "SUPPORTS" for item in result.hypothesis_results),
        "challenge_count": sum(item.status == "CHALLENGES" for item in result.hypothesis_results),
    })

print(json.dumps({
    "training_observation_ids": ["train-a", "train-b"],
    "frozen_hypothesis_count": len(frozen.proposals),
    "variants": results,
    "interpretation": "EXACT_CONTEXT_SENSITIVITY_DIAGNOSTIC",
    "semantic_transfer_claimed": False,
    "hypotheses_mutated": False,
}, ensure_ascii=False, indent=2))
