"""Controlled structural candidate generation from article context signatures."""
from nca.question_generation import ResearchQuestion
from nca.structural_hypothesis_generation import generate_structural_hypotheses


def main():
    question = ResearchQuestion(
        question_id="q-controlled-apple",
        candidate_id="pat-controlled-apple",
        candidate_value="苹果",
        question_kind="CROSS_SOURCE_CONTEXT_REPLICATION",
        prompt="Do observed context relations recur in new sources?",
        context_ids=("ctx-1", "ctx-2", "ctx-3", "ctx-4"),
        context_signatures=(("我吃", "。"), ("我买", "。"),
                            ("", "公司"), ("", "手机")),
        article_ids=("article-1", "article-2"),
        source_ids=("source-1", "source-2"),
    )
    result = generate_structural_hypotheses(question)
    assert result.status == "CANDIDATES_GENERATED"
    assert len(result.proposals) >= 2
    assert all(item.hypothesis.status == "CANDIDATE" for item in result.proposals)
    print({
        "candidate": question.candidate_value,
        "generated_structural_hypotheses": len(result.proposals),
        "rejected_patterns_with_observed_counterexamples": len(result.rejected_patterns),
        "all_hypotheses_remain_candidate": all(
            item.hypothesis.status == "CANDIDATE" for item in result.proposals
        ),
        "hypotheses_linked_to_context_evidence": all(
            bool(item.evidence_context_ids) for item in result.proposals
        ),
        "semantic_meaning_inferred": False,
        "truth_verified": False,
        "new_material_tested": False,
    })


if __name__ == "__main__":
    main()
