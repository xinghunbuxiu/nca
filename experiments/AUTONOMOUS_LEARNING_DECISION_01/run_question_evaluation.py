"""Controlled aggregation example; values are illustrative, not NCA results."""
from types import SimpleNamespace
from nca.learning_question_evaluation import LearningOutcome, QuestionReview, evaluate_learning_questions

def main() -> None:
    plan = SimpleNamespace(task_id="question-utility-demo", questions=(
        SimpleNamespace(question_id="q-mechanism", criterion_id="gap-mechanism"),))
    result = evaluate_learning_questions(plan=plan, reviews=(QuestionReview(
        review_id="review-1", question_id="q-mechanism", criterion_id="gap-mechanism",
        reviewer_id="reviewer-1", gap_relevance=4, answerability=3, non_leading=4,
        discriminative_value=3, rationale="Reviewer judged it targets the declared gap.",
        evidence_refs=("criterion:gap-mechanism", "blind-review:case-1")),),
        outcomes=(LearningOutcome(outcome_id="learner-1", question_id="q-mechanism",
            learner_id="learner-1", direct_pre=0.25, direct_post=0.75,
            transfer_pre=0.0, transfer_post=0.5),))
    for item in result.questions:
        print(item)
    print("Interpretation: descriptive aggregation only; no semantic or causal claim.")

if __name__ == "__main__":
    main()
