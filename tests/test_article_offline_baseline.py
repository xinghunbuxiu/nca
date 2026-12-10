from experiments.run_article_offline_baseline import build_report


def test_offline_baseline_starts_from_raw_text_without_semantic_inputs():
    report = build_report(
        "Rain falls from clouds. Rain reaches rivers. Rivers flow toward the sea.",
        "baseline-source-01",
    )

    assert report["input"]["character_count"] > 0
    assert report["observations"]["sentence_count"] == 3
    assert report["observations"]["surface_candidate_count"] > 0
    assert report["controls"] == {
        "human_annotation_input": False,
        "semantic_inference_backend": False,
        "web_search": False,
        "pretrained_language_model": False,
        "candidate_status": "CANDIDATE_ONLY",
    }
    assert report["capability_boundary"]["word_or_concept_meaning"] == "NOT_IMPLEMENTED"
    assert report["capability_boundary"]["autonomous_knowledge_gap_diagnosis"] == "NOT_IMPLEMENTED"


def test_offline_baseline_rejects_empty_article():
    try:
        build_report("  ", "baseline-source-02")
    except ValueError as exc:
        assert "article_text" in str(exc)
    else:
        raise AssertionError("empty article must be rejected")
