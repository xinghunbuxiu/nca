import tempfile
import unittest

from nca.knowledge_archive import KnowledgeArchive, validate_record_set
from nca.knowledge_comparison import compare_claims_and_propose_revision
from nca.knowledge_revision import KnowledgeRevisionError, review_dispute_proposal
from test_knowledge_comparison import make_claim_pair


class KnowledgeRevisionTests(unittest.TestCase):
    def _proposal(self, archive):
        rows, claims, evidence_ids = make_claim_pair(archive)
        result = compare_claims_and_propose_revision(
            archive=archive, records=rows, older_claim_id=claims[0]["record_id"],
            newer_claim_id=claims[1]["record_id"],
            comparator=lambda *_: {"relation": "CONTRADICTS",
                "rationale": "The propositions conflict under the same stated scope.",
                "evidence_refs": evidence_ids, "missing_information": []},
            comparator_id="fixture-comparator", comparator_version="1",
            created_at="2026-12-08T00:00:00Z")
        outputs = [archive.get_record(d) for d in result["record_blob_digests"]]
        correction = next(row for row in outputs if row["record_type"] == "correction")
        return rows + outputs, claims, correction

    def test_approved_review_appends_supersession_without_mutating_claims(self):
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            records, claims, proposal = self._proposal(archive)
            originals = [dict(row) for row in claims]
            result = review_dispute_proposal(archive=archive, records=records,
                dispute_correction_id=proposal["record_id"], reviewer_id="reviewer:independent-01",
                decision="APPROVE_SUPERSESSION",
                rationale="Independent review confirms the replacement within the stated scope.",
                created_at="2026-12-08T01:00:00Z")
            outputs = [archive.get_record(d) for d in result["record_blob_digests"]]
            correction = next(row for row in outputs if row["record_type"] == "correction")
            self.assertEqual(correction["payload"]["action"], "SUPERSEDE")
            self.assertEqual(correction["lifecycle"]["state"], "ACCEPTED")
            self.assertEqual(correction["payload"]["replacement_ref"]["record_id"], claims[1]["record_id"])
            self.assertEqual(claims, originals)
            self.assertFalse(result["historical_claims_mutated"])
            self.assertEqual(result["effective_target_state"], "SUPERSEDED")
            validate_record_set(records + outputs)

    def test_rejected_review_preserves_original_claim_state(self):
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            records, claims, proposal = self._proposal(archive)
            result = review_dispute_proposal(archive=archive, records=records,
                dispute_correction_id=proposal["record_id"], reviewer_id="reviewer:independent-02",
                decision="REJECT_PROPOSAL",
                rationale="The apparent conflict is explained by a population mismatch.",
                created_at="2026-12-08T01:00:00Z")
            outputs = [archive.get_record(d) for d in result["record_blob_digests"]]
            correction = next(row for row in outputs if row["record_type"] == "correction")
            self.assertEqual(correction["lifecycle"]["state"], "REJECTED")
            self.assertEqual(correction["payload"]["action"], "DISPUTE")
            self.assertEqual(claims[0]["lifecycle"]["state"], "UNDER_REVIEW")
            self.assertEqual(result["effective_target_state"], "UNDER_REVIEW")

    def test_review_requires_both_claims_evidence(self):
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            records, claims, proposal = self._proposal(archive)
            from nca.knowledge_records import seal_record
            proposal["payload"]["supporting_evidence"] = proposal["payload"]["supporting_evidence"][:1]
            proposal = seal_record(proposal)
            records = [r for r in records if r["record_id"] != proposal["record_id"]] + [proposal]
            event = next(r for r in records if r["record_type"] == "learning_event"
                         and r["payload"]["event_type"] == "REVIEW")
            event["payload"]["output_refs"] = [
                {**ref, "digest": proposal["content_digest"]}
                if ref["record_id"] == proposal["record_id"] else ref
                for ref in event["payload"]["output_refs"]
            ]
            event = seal_record(event)
            records = [r for r in records if r["record_id"] != event["record_id"]] + [event]
            with self.assertRaisesRegex(KnowledgeRevisionError, "both compared claims"):
                review_dispute_proposal(archive=archive, records=records,
                    dispute_correction_id=proposal["record_id"], reviewer_id="reviewer:one",
                    decision="APPROVE_SUPERSESSION", rationale="Insufficient review.",
                    created_at="2026-12-08T01:00:00Z")

    def test_review_rejects_already_disposed_proposal(self):
        with tempfile.TemporaryDirectory() as root:
            archive = KnowledgeArchive(root)
            records, claims, proposal = self._proposal(archive)
            first = review_dispute_proposal(archive=archive, records=records,
                dispute_correction_id=proposal["record_id"], reviewer_id="reviewer:one",
                decision="REJECT_PROPOSAL", rationale="Insufficient evidence.",
                created_at="2026-12-08T01:00:00Z")
            outputs = [archive.get_record(d) for d in first["record_blob_digests"]]
            with self.assertRaisesRegex(KnowledgeRevisionError, "already has a recorded review decision"):
                review_dispute_proposal(archive=archive, records=records + outputs,
                    dispute_correction_id=proposal["record_id"], reviewer_id="reviewer:two",
                    decision="APPROVE_SUPERSESSION", rationale="Second review.",
                    created_at="2026-12-08T02:00:00Z")


if __name__ == "__main__":
    unittest.main()
