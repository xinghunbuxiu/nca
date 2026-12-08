"""Blind runner for source-grounded multi-claim article interpretation."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from typing import Any

from nca.article_interpretation import ArticleEvidenceSpan
from nca.article_learning import split_article
from nca.cognition import Observation
from nca.article_relations import RELATION_KINDS
from nca.semantic_inference import (
    SemanticInferenceError, StructuredInferenceBackend, interpret_article_with_backend,
)


class ArticleBenchmarkRunError(ValueError):
    pass


@dataclass(frozen=True)
class ArticleBenchmarkRun:
    benchmark_id: str
    benchmark_version: str
    backend_id: str
    backend_version: str
    predictions: dict[str, dict[str, Any]]
    inference_audits: dict[str, dict[str, str]]
    errors: dict[str, str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": 4,
            "benchmark_id": self.benchmark_id,
            "benchmark_version": self.benchmark_version,
            "backend_id": self.backend_id,
            "backend_version": self.backend_version,
            "predictions": self.predictions,
            "inference_audits": self.inference_audits,
            "errors": self.errors,
        }


def _frame_prediction(frame, spans_by_id):
    cited = [spans_by_id[span_id] for span_id in frame.evidence_span_ids]
    return {
        "claim_id": frame.claim_id,
        "frame": {
            "subject": frame.subject,
            "predicate": frame.predicate,
            "object": frame.object,
            "polarity": frame.polarity,
            "modality": frame.modality,
            "conditions": list(frame.conditions),
            "population_scope": frame.population_scope,
            "temporal_scope": frame.temporal_scope,
            "quantitative_qualifiers": [
                {"value": q.value, "comparator": q.comparator, "unit": q.unit}
                for q in frame.quantitative_qualifiers
            ],
            "relation_kind": frame.relation_kind,
        },
        "evidence_spans": [
            {"start": span.start, "end": span.end} for span in cited
        ],
    }


def run_article_interpretation_benchmark(
    benchmark: dict[str, Any],
    backend: StructuredInferenceBackend,
) -> ArticleBenchmarkRun:
    """Run without labels; preserve every validated claim frame per article.

    Empty frame lists are explicit abstentions. Backend/decoding errors remain
    errors, not abstentions. Claim multiplicity is never silently truncated.
    """
    if not isinstance(benchmark, dict):
        raise ArticleBenchmarkRunError("benchmark must be an object")
    benchmark_id = benchmark.get("benchmark_id")
    version = benchmark.get("version")
    cases = benchmark.get("cases")
    if not isinstance(benchmark_id, str) or not benchmark_id.strip():
        raise ArticleBenchmarkRunError("benchmark_id is required")
    if not isinstance(version, str) or not version.strip():
        raise ArticleBenchmarkRunError("benchmark version is required")
    if not isinstance(cases, list) or not cases:
        raise ArticleBenchmarkRunError("benchmark cases must be a non-empty list")

    predictions, audits, errors, seen = {}, {}, {}, set()
    for case in cases:
        if not isinstance(case, dict):
            raise ArticleBenchmarkRunError("each benchmark case must be an object")
        case_id, article_text = case.get("id"), case.get("article_text")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in seen:
            raise ArticleBenchmarkRunError("case IDs must be unique non-empty strings")
        seen.add(case_id)
        if not isinstance(article_text, str) or not article_text.strip():
            raise ArticleBenchmarkRunError(f"{case_id}: article_text is required")

        digest = hashlib.sha256(article_text.encode("utf-8")).hexdigest()
        article = Observation.create(
            "blind-" + digest[:24], article_text, "blind-source-" + digest[:16]
        )
        units = split_article(article)
        spans = tuple(
            ArticleEvidenceSpan.create(article, unit.start, unit.end) for unit in units
        )
        if not spans:
            errors[case_id] = "article produced no source evidence spans"
            continue
        try:
            interpretation, inference = interpret_article_with_backend(article, spans, backend)
        except (SemanticInferenceError, TypeError, ValueError) as exc:
            errors[case_id] = f"{type(exc).__name__}: {exc}"
            continue

        span_by_id = {span.span_id: span for span in spans}
        frames = [
            _frame_prediction(claim.semantic_frame, span_by_id)
            for claim in interpretation.claims
        ]
        claim_relations = [
            {
                "relation_id": relation.relation_id,
                "source_claim_id": relation.source_claim_id,
                "target_claim_id": relation.target_claim_id,
                "relation_kind": relation.relation_kind,
                "evidence_spans": [
                    {"start": span_by_id[span_id].start, "end": span_by_id[span_id].end}
                    for span_id in relation.evidence_span_ids
                ],
            }
            for relation in interpretation.claim_relations
        ]
        argument_nodes = [
            {"node_id": node.node_id, "claim_id": node.claim_id, "roles": list(node.roles),
             "attribution": node.attribution,
             "evidence_spans": [{"start": span_by_id[sid].start, "end": span_by_id[sid].end}
                                for sid in node.evidence_span_ids]}
            for node in interpretation.argument_structure.nodes
        ]
        argument_links = [
            {"link_id": link.link_id, "source_claim_id": link.source_claim_id,
             "target_claim_id": link.target_claim_id, "link_kind": link.link_kind,
             "evidence_spans": [{"start": span_by_id[sid].start, "end": span_by_id[sid].end}
                                for sid in link.evidence_span_ids]}
            for link in interpretation.argument_structure.links
        ]
        predictions[case_id] = {
            "abstained": not frames, "frames": frames, "relations": claim_relations,
            "argument_structure": {"nodes": argument_nodes, "links": argument_links},
        }
        audits[case_id] = {
            "backend_id": inference.backend_id,
            "backend_version": inference.backend_version,
            "article_id": inference.article_id,
            "raw_output_sha256": inference.raw_output_sha256,
            "raw_output": inference.raw_output,
        }

    return ArticleBenchmarkRun(
        benchmark_id, version, backend.backend_id, backend.backend_version,
        predictions, audits, errors,
    )
