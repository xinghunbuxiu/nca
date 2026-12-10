import tempfile
import unittest
from pathlib import Path

from nca.learning_event_ledger import AppendOnlyLearningLedger
from nca.learning_provider_protocol import UsageMeasure
from nca.learning_usage_budget import UsageLimit
from nca.learning_usage_budget_persistence import (
    LearningUsageBudgetPersistenceError, PersistentLearningUsageBudget,
)


class PersistentLearningUsageBudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "events.jsonl"
        self.limits = (UsageLimit("requests", "count", 5),
                       UsageLimit("tokens", "count", 1000))

    def open_budget(self, limits=None):
        return PersistentLearningUsageBudget.open(
            budget_id="session-1", actor="test", limits=limits or self.limits,
            event_ledger=AppendOnlyLearningLedger(self.path))

    def test_reservation_and_unknown_hold_survive_restart(self):
        budget = self.open_budget()
        budget.reserve(operation_id="search-1", maximum_usage=(
            UsageMeasure("requests", 2, "count"),
            UsageMeasure("tokens", 800, "count")))
        budget.mark_unknown(operation_id="search-1")
        reopened = self.open_budget()
        self.assertEqual(reopened.projection.remaining()[("requests", "count")], 3)
        self.assertEqual(reopened.projection.remaining()[("tokens", "count")], 200)
        self.assertEqual(reopened.projection.reservations[0].state, "UNKNOWN")

    def test_settlement_survives_restart_and_releases_unused_budget(self):
        budget = self.open_budget()
        budget.reserve(operation_id="search-1", maximum_usage=(
            UsageMeasure("requests", 3, "count"),
            UsageMeasure("tokens", 900, "count")))
        budget.settle(operation_id="search-1", actual_usage=(
            UsageMeasure("requests", 1, "count"),
            UsageMeasure("tokens", 300, "count")))
        reopened = self.open_budget()
        self.assertEqual(reopened.projection.remaining()[("requests", "count")], 4)
        self.assertEqual(reopened.projection.remaining()[("tokens", "count")], 700)
        self.assertEqual(reopened.projection.reservations[0].state, "SETTLED")

    def test_configuration_is_immutable(self):
        self.open_budget()
        changed = (UsageLimit("requests", "count", 6),
                   UsageLimit("tokens", "count", 1000))
        with self.assertRaisesRegex(LearningUsageBudgetPersistenceError, "mismatch"):
            self.open_budget(changed)

    def test_overrun_is_durable_and_blocks_new_reservations(self):
        budget = self.open_budget()
        budget.reserve(operation_id="search-1",
                       maximum_usage=(UsageMeasure("requests", 1, "count"),))
        budget.settle(operation_id="search-1",
                      actual_usage=(UsageMeasure("requests", 7, "count"),))
        reopened = self.open_budget()
        self.assertEqual(reopened.projection.exceeded(), {("requests", "count"): 2})
        with self.assertRaisesRegex(LearningUsageBudgetPersistenceError, "exceeds remaining"):
            reopened.reserve(operation_id="search-2",
                             maximum_usage=(UsageMeasure("requests", 1, "count"),))

    def test_duplicate_reservation_is_rejected_after_restart(self):
        budget = self.open_budget()
        budget.reserve(operation_id="search-1",
                       maximum_usage=(UsageMeasure("requests", 1, "count"),))
        reopened = self.open_budget()
        with self.assertRaisesRegex(LearningUsageBudgetPersistenceError, "already"):
            reopened.reserve(operation_id="search-1",
                             maximum_usage=(UsageMeasure("requests", 1, "count"),))


if __name__ == "__main__":
    unittest.main()
