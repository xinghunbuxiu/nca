"""Offline raw-article baseline without annotations or semantic providers.

This runner measures only sentence-boundary extraction and repeated surface
patterns. It deliberately makes no semantic, truth, or learning claims.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from nca.article_learning import ArticleLearningSession
from nca.candidate_discovery import CandidateDiscoveryConfig
from nca.cognition import Observation


def build_report(article_text: str, source_id: str) -> dict[str, Any]:
    if not isinstance(article_text, str) or not article_text.strip():
        raise ValueError("article_text must be non-empty")
    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError("source_id must be non-empty")

    digest = hashlib.sha256(article_text.encode("utf-8")).hexdigest()
    article = Observation.create("offline-" + digest[:24], article_text, source_id)
    session = ArticleLearningSession(CandidateDiscoveryConfig(
        min_length=2,
        max_length=8,
        min_occurrences=2,
        context_window=3,
        min_distinct_observations=2,
        min_distinct_sources=1,
        min_distinct_content_hashes=1,
        min_distinct_content_families=1,
    ))
    session.add_article(article)
    result = session.analyze()

    return {
        "schema_version": 1,
        "experiment": "NCA-OFFLINE-RAW-ARTICLE-BASELINE-01",
        "classification": "raw_text_sentence_and_surface_pattern_observation_only",
        "input": {
            "source_id": source_id,
            "article_id": article.observation_id,
            "content_sha256": digest,
            "character_count": len(article_text),
        },
        "observations": {
            "sentence_count": len(result.sentences),
            "sentences": [
                {
                    "sentence_id": row.sentence_id,
                    "start": row.start,
                    "end": row.end,
                    "content_sha256": row.content_sha256,
                }
                for row in result.sentences
            ],
            "surface_candidate_count": len(result.candidates),
            "surface_candidates": [
                {
                    "candidate_id": item.candidate_id,
                    "value": item.value,
                    "occurrence_count": item.occurrence_count,
                    "distinct_sentences": item.distinct_sentences,
                    "distinct_left_contexts": item.distinct_left_contexts,
                    "distinct_right_contexts": item.distinct_right_contexts,
                    "status": item.status,
                    "evidence": [
                        {
                            "sentence_id": occurrence.sentence_id,
                            "article_start": occurrence.article_start,
                            "article_end": occurrence.article_end,
                            "left_context": occurrence.left_context,
                            "right_context": occurrence.right_context,
                        }
                        for occurrence in item.occurrences
                    ],
                }
                for item in result.candidates
            ],
        },
        "capability_boundary": {
            "raw_text_ingest": "IMPLEMENTED",
            "sentence_boundary_extraction": "IMPLEMENTED_HEURISTIC",
            "repeated_surface_pattern_discovery": "IMPLEMENTED",
            "word_or_concept_meaning": "NOT_IMPLEMENTED",
            "claim_and_relation_understanding": "NOT_IMPLEMENTED_WITHOUT_SEMANTIC_BACKEND",
            "author_vs_interpreter_attribution": "NOT_EVALUATED",
            "autonomous_knowledge_gap_diagnosis": "NOT_IMPLEMENTED",
            "autonomous_learning_question_generation": "NOT_IMPLEMENTED",
            "knowledge_acceptance": "NOT_PERFORMED",
            "independent_semantic_verification": "NOT_PERFORMED",
        },
        "controls": {
            "human_annotation_input": False,
            "semantic_inference_backend": False,
            "web_search": False,
            "pretrained_language_model": False,
            "candidate_status": "CANDIDATE_ONLY",
        },
        "limitations": [
            "Sentence splitting uses a small punctuation and line-break heuristic.",
            "Candidates are repeated character substrings, not words or concepts.",
            "A repeated pattern is not evidence that the system understands its meaning.",
            "This run cannot establish autonomous gap discovery or knowledge acquisition.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="UTF-8 plain-text article")
    parser.add_argument("--source-id", required=True, help="Stable source identifier")
    parser.add_argument("--output", type=Path, help="Write JSON report to this path; otherwise stdout")
    args = parser.parse_args()

    text = args.input.read_text(encoding="utf-8")
    report = build_report(text, args.source_id)
    serialized = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(serialized, encoding="utf-8")
    else:
        print(serialized, end="")


if __name__ == "__main__":
    main()
