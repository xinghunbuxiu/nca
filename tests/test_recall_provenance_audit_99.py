import unittest
from dataclasses import replace

from experiments.partial_recall_provenance_audit_99 import (
    _build_context, validate_record_lineage,
)


class RecallProvenanceAudit99Tests(unittest.TestCase):
    def setUp(self):
        self.ledger, self.report, self.records = _build_context()

    def _record(self, content_id):
        return next(row for row in self.records if row.content_id == content_id)

    def test_all_prototype_98_records_have_ledger_backed_lineage(self):
        for record in self.records:
            with self.subTest(content_id=record.content_id):
                result = validate_record_lineage(record, self.ledger, self.report)
                self.assertTrue(result.valid)
                self.assertEqual(result.expected_source_event_ids, result.actual_source_event_ids)

    def test_recalled_record_rejects_fabricated_source(self):
        record = self._record("recalled:detail:blue")
        forged = replace(record, source_event_ids=("prior-cup-kitchen-1",))
        with self.assertRaisesRegex(ValueError, "does not match report evidence"):
            validate_record_lineage(forged, self.ledger, self.report)

    def test_report_rejects_nonexistent_source_event(self):
        record = self._record("recalled:detail:blue")
        forged_record = replace(record, source_event_ids=("missing-event",))
        forged_report = replace(
            self.report,
            evidence=tuple(
                replace(row, source_event_ids=("missing-event",))
                if row.signal_id == "detail:blue" else row
                for row in self.report.evidence
            ),
        )
        with self.assertRaisesRegex(ValueError, "source event is absent from ledger"):
            validate_record_lineage(forged_record, self.ledger, forged_report)

    def test_inference_rejects_union_instead_of_premise_intersection(self):
        record = self._record("inferred:cup-blue-in-kitchen")
        forged = replace(record, source_event_ids=(
            "current-episode-kitchen", "current-episode-office",
        ))
        with self.assertRaisesRegex(ValueError, "premise-source intersection"):
            validate_record_lineage(forged, self.ledger, self.report)

    def test_recalled_record_rejects_content_signal_mismatch(self):
        record = self._record("recalled:detail:blue")
        forged = replace(record, content="detail:red")
        with self.assertRaisesRegex(ValueError, "does not match its supporting signal"):
            validate_record_lineage(forged, self.ledger, self.report)

    def test_attributed_source_must_be_a_report_candidate(self):
        record = self._record("recalled:detail:red")
        forged = replace(record, attributed_source_event_ids=("prior-cup-kitchen-1",))
        with self.assertRaisesRegex(ValueError, "not a candidate"):
            validate_record_lineage(forged, self.ledger, self.report)

    def test_report_cannot_bind_a_signal_to_an_unrelated_ledger_event(self):
        from dataclasses import replace
        record = self._record("recalled:detail:blue")
        forged_report = replace(
            self.report,
            evidence=tuple(
                replace(row, source_event_ids=("current-episode-office",))
                if row.signal_id == "detail:blue" else row
                for row in self.report.evidence
            ),
        )
        with self.assertRaisesRegex(ValueError, "not present in its ledger source event"):
            validate_record_lineage(record, self.ledger, forged_report)

    def test_inferred_record_must_match_a_ledger_inference_event(self):
        record = self._record("inferred:cup-blue-in-kitchen")
        forged = replace(record, content="cup:red_in_office")
        with self.assertRaisesRegex(ValueError, "exactly one ledger inference event"):
            validate_record_lineage(forged, self.ledger, self.report)

    def test_expectation_rejects_current_episode_as_historical_basis(self):
        record = self._record("expected:place-kitchen")
        forged = replace(record, source_event_ids=("current-episode-kitchen",))
        with self.assertRaisesRegex(ValueError, "expectation evidence"):
            validate_record_lineage(forged, self.ledger, self.report)

    def test_expectation_rejects_wrong_event_type(self):
        record = self._record("expected:place-kitchen")
        forged = replace(record, expectation_event_id="current-episode-kitchen")
        with self.assertRaisesRegex(ValueError, "not a temporal expectation"):
            validate_record_lineage(forged, self.ledger, self.report)

    def test_expectation_rejects_content_value_mismatch(self):
        record = self._record("expected:place-kitchen")
        forged = replace(record, content="detail:red")
        with self.assertRaisesRegex(ValueError, "does not match expectation"):
            validate_record_lineage(forged, self.ledger, self.report)


if __name__ == "__main__":
    unittest.main()
