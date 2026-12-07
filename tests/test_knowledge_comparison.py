import hashlib
import tempfile
import unittest

from nca.knowledge_archive import KnowledgeArchive, validate_record_set
from nca.knowledge_comparison import (
    KnowledgeComparisonError, compare_claims_and_propose_revision,
)
from nca.knowledge_records import seal_record
from nca.article_interpretation import ArticleEvidenceSpan, ArticleInterpretation, ClaimCandidate, ConceptCandidate
from nca.article_knowledge_projection import project_article_interpretation
from nca.cognition import Observation


def base_record(record_id, record_type, payload, *, parents=None, source_refs=None, state="UNDER_REVIEW"):
    provenance = {"method": "comparison-test-fixture"}
    if parents:
        provenance["parents"] = parents
    if source_refs:
        provenance["source_refs"] = source_refs
    return {
        "schema": "NCA-KNOWLEDGE-RECORD",
        "schema_version": "1.0.0",
        "record_id": record_id,
        "record_type": record_type,
        "created_at": "2026-12-08T00:00:00Z",
        "origin_node": "nca:test",
        "producer": {"name": "test-fixture", "version": "1"},
        "provenance": provenance,
        "access": {"classification": "INTERNAL"},
        "retention": {"class": "PERMANENT_RESEARCH"},
        "lifecycle": {"state": state},
        "content_digest": "sha256:" + "0" * 64,
        "payload": payload,
    }


def make_claim_pair(archive):
    rows = []
    claims = []
    evidence_ids = []
    for suffix, proposition in (
        ("old", "A causes B under condition C."),
        ("new", "A does not cause B under condition C."),
    ):
        raw = ("source " + suffix).encode()
        object_digest = archive.put_object(raw)
        source = seal_record(base_record(
            "source-" + suffix, "source", {
                "media_type": "text/plain; charset=utf-8",
                "byte_length": len(raw),
                "object_digest": object_digest,
                "acquisition_method": "test-fixture",
            }, state="INGESTED",
        ))
        source_ref = {"record_id": source["record_id"], "record_type": "source", "digest": source["content_digest"]}
        evidence = seal_record(base_record(
            "evidence-" + suffix, "evidence", {
                "evidence_kind": "SOURCE_STATEMENT",
                "source_ref": source_ref,
                "locator": {"byte_start": 0, "byte_end": len(raw)},
                "excerpt_digest": "sha256:" + hashlib.sha256(raw).hexdigest(),
                "independence_status": "UNKNOWN",
            }, source_refs=[source_ref],
        ))
        evidence_ref = {"record_id": evidence["record_id"], "record_type": "evidence", "digest": evidence["content_digest"]}
        claim = seal_record(base_record(
            "claim-" + suffix, "claim", {
                "proposition": proposition,
                "claim_kind": "SOURCE_ASSERTION",
                "scope": "condition C",
                "supporting_evidence": [evidence_ref],
            }, parents=[evidence_ref], source_refs=[source_ref],
        ))
        rows.extend([source, evidence, claim])
        claims.append(claim)
        evidence_ids.append(evidence["record_id"])
    validate_record_set(rows)
    return rows, claims, evidence_ids


class KnowledgeComparisonTests(unittest.TestCase):
    def test_contradiction_creates_dispute_proposal_without_mutating_old_claim(self):
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            rows, claims, evidence_ids = make_claim_pair(archive)
            old_before = claims[0].copy()

            def comparator(old, new, evidence):
                self.assertEqual(len(evidence), 2)
                return {
                    "relation": "CONTRADICTS",
                    "rationale": "The claims assert incompatible outcomes under the same stated condition.",
                    "evidence_refs": evidence_ids,
                    "missing_information": [],
                }

            result = compare_claims_and_propose_revision(
                archive=archive, records=rows,
                older_claim_id="claim-old", newer_claim_id="claim-new",
                comparator=comparator, comparator_id="fixture-comparator",
                comparator_version="1", created_at="2026-12-08T00:00:00Z",
            )
            self.assertEqual(result["relation"], "CONTRADICTS")
            self.assertEqual(result["revision_proposal"], "DISPUTE")
            self.assertTrue(result["old_claim_lifecycle_unchanged"])
            self.assertFalse(result["distinct_sources_are_proven_independent"])
            self.assertEqual(claims[0], old_before)
            output_records = [archive.get_record(x) for x in result["record_blob_digests"]]
            by_type = {row["record_type"]: row for row in output_records if row["record_type"] != "learning_event"}
            self.assertEqual(by_type["relation"]["payload"]["predicate"], "CONTRADICTS")
            self.assertEqual(by_type["uncertainty"]["payload"]["uncertainty_kind"], "CONFLICT")
            self.assertEqual(by_type["correction"]["payload"]["action"], "DISPUTE")
            self.assertTrue(all(row["lifecycle"]["state"] == "UNDER_REVIEW" for row in output_records))
            self.assertEqual(result["validation"]["record_count"], 10)

    def test_uncertain_comparison_records_missing_information_without_dispute(self):
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            rows, claims, evidence_ids = make_claim_pair(archive)
            result = compare_claims_and_propose_revision(
                archive=archive, records=rows,
                older_claim_id=claims[0]["record_id"], newer_claim_id=claims[1]["record_id"],
                comparator=lambda *_: {
                    "relation": "UNCERTAIN", "rationale": "The scope cannot be aligned.",
                    "evidence_refs": [], "missing_information": ["Comparable population definition"],
                },
                comparator_id="fixture-comparator", comparator_version="1",
                created_at="2026-12-08T00:00:00Z",
            )
            self.assertEqual(result["revision_proposal"], "NONE")
            output = [archive.get_record(x) for x in result["record_blob_digests"]]
            self.assertEqual(sum(x["record_type"] == "uncertainty" for x in output), 1)
            self.assertEqual(sum(x["record_type"] == "correction" for x in output), 0)

    def test_substantive_relation_requires_evidence_from_both_claims(self):
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            rows, claims, evidence_ids = make_claim_pair(archive)
            with self.assertRaisesRegex(KnowledgeComparisonError, "evidence from both claims"):
                compare_claims_and_propose_revision(
                    archive=archive, records=rows,
                    older_claim_id=claims[0]["record_id"], newer_claim_id=claims[1]["record_id"],
                    comparator=lambda *_: {
                        "relation": "CONTRADICTS", "rationale": "Contradiction.",
                        "evidence_refs": [evidence_ids[0]], "missing_information": [],
                    },
                    comparator_id="fixture-comparator", comparator_version="1",
                    created_at="2026-12-08T00:00:00Z",
                )

    def test_same_source_is_not_treated_as_independent_comparison(self):
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            rows, claims, evidence_ids = make_claim_pair(archive)
            claims[1]["provenance"]["source_refs"] = claims[0]["provenance"]["source_refs"]
            claims[1] = seal_record(claims[1])
            rows[5] = claims[1]
            with self.assertRaisesRegex(KnowledgeComparisonError, "distinct source"):
                compare_claims_and_propose_revision(
                    archive=archive, records=rows,
                    older_claim_id=claims[0]["record_id"], newer_claim_id=claims[1]["record_id"],
                    comparator=lambda *_: {}, comparator_id="fixture-comparator",
                    comparator_version="1", created_at="2026-12-08T00:00:00Z",
                )

    def test_end_to_end_two_articles_create_conflict_proposal(self):
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            articles = [
                Observation.create("article-old", "在条件C下，A导致B。", "paper-old"),
                Observation.create("article-new", "在条件C下，A不导致B。", "paper-new"),
            ]
            candidate_claim_ids = ["claim-old-article", "claim-new-article"]
            actual_claim_ids = []
            projected_records = []
            evidence_by_claim = {}
            for article, claim_id, concept_id, claim_text in zip(
                articles, candidate_claim_ids, ["concept-old", "concept-new"],
                ["A causes B under condition C.", "A does not cause B under condition C."],
            ):
                span = ArticleEvidenceSpan.create(article, 0, len(article.content))
                interpretation = ArticleInterpretation(
                    article_id=article.observation_id,
                    interpreter_id="fixture-article-interpreter",
                    interpreter_version="1",
                    spans=(span,),
                    concepts=(ConceptCandidate(
                        concept_id, "A-B causal relation", "Candidate concept from source",
                        (span.span_id,),
                    ),),
                    claims=(ClaimCandidate(
                        claim_id, claim_text, "descriptive", (concept_id,),
                        (span.span_id,),
                    ),),
                    relations=(),
                )
                projection = project_article_interpretation(
                    archive=archive, article=article, interpretation=interpretation,
                    created_at="2026-12-08T00:00:00Z", language="en",
                )
                projected_records.extend(
                    archive.get_record(digest)
                    for digest in projection["record_blob_digests"]
                )
                claim = next(
                    row for row in projected_records
                    if row["record_type"] == "claim"
                    and row["payload"]["proposition"] == claim_text
                )
                actual_claim_ids.append(claim["record_id"])
                evidence_by_claim[claim["record_id"]] = [
                    ref["record_id"] for ref in claim["payload"]["supporting_evidence"]
                ]

            result = compare_claims_and_propose_revision(
                archive=archive, records=projected_records,
                older_claim_id=actual_claim_ids[0], newer_claim_id=actual_claim_ids[1],
                comparator=lambda old, new, evidence: {
                    "relation": "CONTRADICTS",
                    "rationale": "The two source-grounded propositions disagree under the same stated condition.",
                    "evidence_refs": evidence_by_claim[actual_claim_ids[0]] + evidence_by_claim[actual_claim_ids[1]],
                    "missing_information": [],
                },
                comparator_id="fixture-semantic-comparator",
                comparator_version="1",
                created_at="2026-12-08T00:00:00Z",
            )
            self.assertEqual(result["relation"], "CONTRADICTS")
            self.assertEqual(result["revision_proposal"], "DISPUTE")
            self.assertEqual(result["validation"]["record_count"], len(projected_records) + 4)

    def test_exact_retry_is_idempotent(self):
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            rows, claims, evidence_ids = make_claim_pair(archive)
            args = dict(
                archive=archive, records=rows,
                older_claim_id=claims[0]["record_id"], newer_claim_id=claims[1]["record_id"],
                comparator=lambda *_: {
                    "relation": "CONTRADICTS", "rationale": "Conflict.",
                    "evidence_refs": evidence_ids, "missing_information": [],
                },
                comparator_id="fixture-comparator", comparator_version="1",
                created_at="2026-12-08T00:00:00Z",
            )
            self.assertEqual(compare_claims_and_propose_revision(**args),
                             compare_claims_and_propose_revision(**args))


if __name__ == "__main__":
    unittest.main()
