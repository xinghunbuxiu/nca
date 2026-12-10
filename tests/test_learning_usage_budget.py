import unittest

from nca.learning_provider_protocol import UsageMeasure
from nca.learning_usage_budget import (
    LearningUsageBudgetError, LearningUsageBudgetLedger, UsageLimit,
)


class LearningUsageBudgetTests(unittest.TestCase):
    def setUp(self):
        self.ledger = LearningUsageBudgetLedger((
            UsageLimit("requests", "count", 5),
            UsageLimit("tokens", "count", 1000),
            UsageLimit("provider_cost", "USD_MICROS", 10000),
        ))

    def test_different_metrics_with_same_unit_are_not_combined(self):
        result = self.ledger.reserve(
            operation_id="search-1",
            maximum_usage=(
                UsageMeasure("requests", 1, "count"),
                UsageMeasure("tokens", 900, "count"),
                UsageMeasure("provider_cost", 1000, "USD_MICROS"),
            ),
        )
        self.assertEqual(result.remaining()[("requests", "count")], 4)
        self.assertEqual(result.remaining()[("tokens", "count")], 100)

    def test_unknown_operation_keeps_full_reservation(self):
        reserved = self.ledger.reserve(
            operation_id="search-1",
            maximum_usage=(UsageMeasure("requests", 2, "count"),),
        )
        unknown = reserved.mark_unknown(operation_id="search-1")
        self.assertEqual(unknown.remaining()[("requests", "count")], 3)

    def test_settlement_releases_unused_reservation(self):
        reserved = self.ledger.reserve(
            operation_id="search-1",
            maximum_usage=(UsageMeasure("requests", 3, "count"),),
        )
        settled = reserved.settle(
            operation_id="search-1",
            actual_usage=(UsageMeasure("requests", 1, "count"),),
        )
        self.assertEqual(settled.remaining()[("requests", "count")], 4)

    def test_overrun_is_preserved_and_blocks_new_reservations(self):
        reserved = self.ledger.reserve(
            operation_id="search-1",
            maximum_usage=(UsageMeasure("requests", 1, "count"),),
        )
        settled = reserved.settle(
            operation_id="search-1",
            actual_usage=(UsageMeasure("requests", 7, "count"),),
        )
        self.assertEqual(settled.exceeded(), {("requests", "count"): 2})
        with self.assertRaisesRegex(LearningUsageBudgetError, "exceeds remaining"):
            settled.reserve(
                operation_id="search-2",
                maximum_usage=(UsageMeasure("requests", 1, "count"),),
            )

    def test_unknown_can_only_be_resolved_once(self):
        reserved = self.ledger.reserve(
            operation_id="search-1",
            maximum_usage=(UsageMeasure("requests", 2, "count"),),
        ).mark_unknown(operation_id="search-1")
        settled = reserved.settle(
            operation_id="search-1",
            actual_usage=(UsageMeasure("requests", 1, "count"),),
        )
        with self.assertRaisesRegex(LearningUsageBudgetError, "immutable"):
            settled.settle(
                operation_id="search-1",
                actual_usage=(UsageMeasure("requests", 1, "count"),),
            )


if __name__ == "__main__":
    unittest.main()
