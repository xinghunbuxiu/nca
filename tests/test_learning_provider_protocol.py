import tempfile
import unittest
from pathlib import Path

from nca.knowledge_archive import KnowledgeArchive
from nca.learning_provider_protocol import (
    ArchivedProviderExchange, ExternalLearningActionReceipt,
    ExternalLearningActionRequest, LearningProviderProtocolError,
    ProviderCapabilities, UsageMeasure, archive_provider_exchange,
    authorize_external_learning_action,
)


class LearningProviderProtocolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.archive = KnowledgeArchive(Path(self.temp.name) / "archive")
        self.exchange = archive_provider_exchange(
            archive=self.archive, credential_free_request=True,
            request_bytes=b'{"query":"water cycle"}',
            raw_response_bytes=b'{"results":[{"url":"https://example.org"}]}',
        )
        self.capabilities = ProviderCapabilities(
            "search-provider", "2.1", True, True, True, True,
        )
        self.request = ExternalLearningActionRequest(
            operation_id="operation:search:1",
            idempotency_key="idem:search:1",
            provider_id="search-provider", provider_version="2.1",
            operation_kind="WEB_SEARCH", required_permission="learning.search",
            request_digest=self.exchange.request_digest,
            request_archive_digest=self.exchange.request_digest,
            maximum_billable_usage=(
                UsageMeasure("requests", 1, "requests"),
                UsageMeasure("provider_cost", 500, "USD_MICROS"),
            ),
            created_at="2026-12-10T10:00:00Z",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_archives_exact_request_and_raw_response(self):
        self.assertEqual(
            self.archive.get_object(self.exchange.request_digest),
            b'{"query":"water cycle"}',
        )
        self.assertEqual(
            self.archive.get_object(self.exchange.response_digest),
            b'{"results":[{"url":"https://example.org"}]}',
        )

    def test_request_archival_requires_credential_free_assertion(self):
        with self.assertRaisesRegex(LearningProviderProtocolError, "credential-free"):
            archive_provider_exchange(
                archive=self.archive, credential_free_request=False,
                request_bytes=b"Authorization: secret", raw_response_bytes=b"{}",
            )

    def test_preflight_checks_permission_provider_guarantees_and_budget(self):
        result = authorize_external_learning_action(
            request=self.request, capabilities=self.capabilities,
            available_permissions=("learning.search",),
            remaining_budget_by_measure={("requests", "requests"): 1, ("provider_cost", "USD_MICROS"): 500},
        )
        self.assertTrue(result["authorized"])
        with self.assertRaisesRegex(LearningProviderProtocolError, "permission"):
            authorize_external_learning_action(
                request=self.request, capabilities=self.capabilities,
                available_permissions=(),
                remaining_budget_by_measure={("requests", "requests"): 1, ("provider_cost", "USD_MICROS"): 500},
            )
        with self.assertRaisesRegex(LearningProviderProtocolError, "USD_MICROS"):
            authorize_external_learning_action(
                request=self.request, capabilities=self.capabilities,
                available_permissions=("learning.search",),
                remaining_budget_by_measure={("requests", "requests"): 1, ("provider_cost", "USD_MICROS"): 499},
            )

    def test_preflight_rejects_provider_without_safe_retry_contract(self):
        unsafe = ProviderCapabilities("search-provider", "2.1", False, True, True, True)
        with self.assertRaisesRegex(LearningProviderProtocolError, "mandatory"):
            authorize_external_learning_action(
                request=self.request, capabilities=unsafe,
                available_permissions=("learning.search",),
                remaining_budget_by_measure={"requests": 1, "USD_MICROS": 500},
            )

    def test_success_receipt_is_bound_to_request_and_archived_response(self):
        receipt = ExternalLearningActionReceipt(
            operation_id=self.request.operation_id,
            idempotency_key=self.request.idempotency_key,
            provider_id=self.request.provider_id,
            provider_version=self.request.provider_version,
            request_digest=self.request.request_digest,
            status="SUCCEEDED",
            started_at="2026-12-10T10:00:01Z",
            finished_at="2026-12-10T10:00:02Z",
            actual_usage=(
                UsageMeasure("requests", 1, "requests"),
                UsageMeasure("provider_cost", 450, "USD_MICROS"),
            ),
            response_archive_digest=self.exchange.response_digest,
            provider_request_id="provider-request-77",
        )
        result = receipt.validate_against(self.request, self.capabilities)
        self.assertEqual(result["budget_overrun_by_unit"], {})
        self.assertFalse(result["automatic_retry_authorized"])

    def test_actual_overrun_is_reported_not_erased(self):
        receipt = ExternalLearningActionReceipt(
            operation_id=self.request.operation_id,
            idempotency_key=self.request.idempotency_key,
            provider_id=self.request.provider_id,
            provider_version=self.request.provider_version,
            request_digest=self.request.request_digest,
            status="SUCCEEDED",
            started_at="2026-12-10T10:00:01Z",
            finished_at="2026-12-10T10:00:02Z",
            actual_usage=(
                UsageMeasure("requests", 1, "requests"),
                UsageMeasure("provider_cost", 700, "USD_MICROS"),
            ),
            response_archive_digest=self.exchange.response_digest,
        )
        result = receipt.validate_against(self.request, self.capabilities)
        self.assertEqual(result["budget_overrun_by_unit"], {"USD_MICROS": 700})

    def test_unknown_receipt_requires_reconciliation(self):
        receipt = ExternalLearningActionReceipt(
            operation_id=self.request.operation_id,
            idempotency_key=self.request.idempotency_key,
            provider_id=self.request.provider_id,
            provider_version=self.request.provider_version,
            request_digest=self.request.request_digest,
            status="UNKNOWN",
            started_at="2026-12-10T10:00:01Z",
            finished_at="2026-12-10T10:00:02Z",
            actual_usage=(),
        )
        result = receipt.validate_against(self.request, self.capabilities)
        self.assertTrue(result["requires_reconciliation"])
        self.assertFalse(result["automatic_retry_authorized"])

    def test_receipt_rejects_mismatched_idempotency_and_missing_raw_response(self):
        receipt = ExternalLearningActionReceipt(
            operation_id=self.request.operation_id,
            idempotency_key="wrong-key",
            provider_id=self.request.provider_id,
            provider_version=self.request.provider_version,
            request_digest=self.request.request_digest,
            status="SUCCEEDED",
            started_at="2026-12-10T10:00:01Z",
            finished_at="2026-12-10T10:00:02Z",
            actual_usage=(
                UsageMeasure("requests", 1, "requests"),
                UsageMeasure("provider_cost", 450, "USD_MICROS"),
            ),
        )
        with self.assertRaisesRegex(LearningProviderProtocolError, "idempotency_key"):
            receipt.validate_against(self.request, self.capabilities)


    def test_preflight_keeps_distinct_metrics_separate_when_units_match(self):
        request = ExternalLearningActionRequest(
            "operation:multi", "idem:multi", "search-provider", "2.1",
            "WEB_SEARCH", "learning.search", self.exchange.request_digest,
            self.exchange.request_digest,
            (UsageMeasure("requests", 1, "count"), UsageMeasure("tokens", 100, "count")),
            "2026-12-10T10:00:00Z",
        )
        result = authorize_external_learning_action(
            request=request, capabilities=self.capabilities,
            available_permissions=("learning.search",),
            remaining_budget_by_measure={("requests", "count"): 1, ("tokens", "count"): 100},
        )
        self.assertEqual(len(result["maximum_billable_usage_by_measure"]), 2)
        with self.assertRaisesRegex(LearningProviderProtocolError, "tokens"):
            authorize_external_learning_action(
                request=request, capabilities=self.capabilities,
                available_permissions=("learning.search",),
                remaining_budget_by_measure={("requests", "count"): 1, ("tokens", "count"): 99},
            )


if __name__ == "__main__":
    unittest.main()
