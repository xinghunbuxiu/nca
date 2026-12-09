"""Cross-article evidence assessment and claim revision orchestration.

The assessor and revision policy are injected. This module validates and
records their proposals; it does not provide semantic understanding or certify
truth. Every assessment remains a candidate decision.
"""
from __future__ import annotations

import copy
import hashlib
from typing import Any, Callable

from nca.claim_revision import revise_claim

RELATIONS = frozenset({
    "SUPPORTS", "COUNTERS", "QUALIFIES", "IRRELEVANT", "UNRESOLVED",
})


class CrossArticleRevisionError(ValueError):
    """Invalid source, assessment, or revision contract."""


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _validate_article(article: dict, index: int) -> dict:
    required = {"source_id", "source_text", "evidence_id", "excerpt_start",
                "excerpt_end", "excerpt", "provenance_root", "derived_from"}
    if not isinstance(article, dict) or set(article) != required:
        raise CrossArticleRevisionError(f"article[{index}] has invalid fields")
    for key in ("source_id", "source_text", "evidence_id", "excerpt",
                "provenance_root"):
        if not isinstance(article[key], str) or not article[key].strip():
            raise CrossArticleRevisionError(f"article[{index}].{key} must be non-empty")
    text = article["source_text"]
    start, end = article["excerpt_start"], article["excerpt_end"]
    if type(start) is not int or type(end) is not int or start < 0 or end <= start or end > len(text):
        raise CrossArticleRevisionError(f"article[{index}] has invalid excerpt offsets")
    if text[start:end] != article["excerpt"]:
        raise CrossArticleRevisionError(f"article[{index}] excerpt does not match source")
    if not isinstance(article["provenance_root"], str) or not article["provenance_root"].strip():
        raise CrossArticleRevisionError(f"article[{index}].provenance_root must be non-empty")
    if not isinstance(article["derived_from"], list) or any(
        not isinstance(item, str) or not item.strip() for item in article["derived_from"]
    ):
        raise CrossArticleRevisionError(f"article[{index}].derived_from must be a string list")
    return {
        "evidence_id": article["evidence_id"],
        "provenance_root": article["provenance_root"],
        "derived_from": list(article["derived_from"]),
        "source_id": article["source_id"],
        "source_text": text,
        "source_sha256": _sha256(text),
        "excerpt_start": start,
        "excerpt_end": end,
        "excerpt": article["excerpt"],
    }


def run_cross_article_revision(
    *,
    previous_claim: dict,
    articles: list[dict],
    assessor: Callable[[dict, dict], dict],
    revision_policy: Callable[[dict, list, dict], dict],
    policy_id: str,
    policy_version: str,
) -> dict:
    """Assess each new article against a claim, then append one revision.

    assessor(claim, evidence) returns exactly {relation, rationale}.
    revision_policy(previous, evidence, provenance, assessments) receives the
    candidate relation assessments as explicit inputs and decides
    MAINTAIN/REFINE/SUSPEND/RETRACT. Assessment output is never silently
    discarded or promoted to verified truth.
    """
    if not isinstance(articles, list) or not articles:
        raise CrossArticleRevisionError("at least one new article is required")
    if not callable(assessor) or not callable(revision_policy):
        raise CrossArticleRevisionError("assessor and revision_policy are required")

    evidence = [_validate_article(row, i) for i, row in enumerate(articles)]
    ids = [row["evidence_id"] for row in evidence]
    sources = [row["source_id"] for row in evidence]
    if len(ids) != len(set(ids)):
        raise CrossArticleRevisionError("evidence IDs must be unique")
    if len(sources) != len(set(sources)):
        raise CrossArticleRevisionError("source IDs must be unique per experiment")

    assessments = []
    for row in evidence:
        proposal = assessor(copy.deepcopy(previous_claim), copy.deepcopy(row))
        if not isinstance(proposal, dict) or set(proposal) != {"relation", "rationale"}:
            raise CrossArticleRevisionError("assessor returned an invalid decision shape")
        if proposal["relation"] not in RELATIONS:
            raise CrossArticleRevisionError("assessor returned an unsupported relation")
        if not isinstance(proposal["rationale"], str) or not proposal["rationale"].strip():
            raise CrossArticleRevisionError("assessment rationale must be non-empty")
        assessments.append({
            "evidence_id": row["evidence_id"],
            "source_id": row["source_id"],
            "relation": proposal["relation"],
            "rationale": proposal["rationale"],
            "status": "CANDIDATE",
        })

    def policy_with_assessments(previous, new_evidence, provenance):
        return revision_policy(
            previous, new_evidence, provenance, copy.deepcopy(assessments)
        )

    revision = revise_claim(
        previous=previous_claim,
        new_evidence=evidence,
        policy=policy_with_assessments,
        policy_id=policy_id,
        policy_version=policy_version,
    )
    return {
        "schema_version": 1,
        "claim_id": previous_claim["claim_id"],
        "input_revision_digest": previous_claim["revision_digest"],
        "assessments": assessments,
        "revision": revision,
        "source_manifest": [{
            "source_id": row["source_id"],
            "source_sha256": row["source_sha256"],
            "excerpt_start": row["excerpt_start"],
            "excerpt_end": row["excerpt_end"],
            "excerpt": row["excerpt"],
        } for row in evidence],
        "interpretation_status": "CANDIDATE_ONLY",
        "truth_verified": False,
    }
