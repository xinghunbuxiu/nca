import copy
import unittest

from nca.lifecycle_cognitive_cycle import LifecycleCognitiveCycle


class LifecycleCognitiveCycleStressTests(unittest.TestCase):
    def test_500_record_history_with_interleaved_retraction_and_correction_restores(self):
        cycle = LifecycleCognitiveCycle()
        observed = [
            cycle.observe("树属于植物。", f"source-{index}")
            for index in range(500)
        ]

        # Multiple answers at one boundary must share the historical view,
        # while each answer is still independently recomputed during restore.
        for _ in range(3):
            self.assertEqual(cycle.ask("树属于植物吗？")["status"], "DIRECT")

        for item in observed[:250]:
            cycle.retract(item["evidence_id"], "stress-test withdrawal")

        for _ in range(3):
            self.assertEqual(cycle.ask("树属于植物吗？")["status"], "DIRECT")

        corrected = cycle.correct(
            observed[250]["evidence_id"],
            "树属于动物。",
            "corrected-source",
            "stress-test correction",
        )
        self.assertEqual(cycle.ask("树属于动物吗？")["status"], "DIRECT")
        self.assertEqual(cycle.ask("树属于植物吗？")["status"], "DIRECT")

        snapshot = cycle.snapshot()
        restored = LifecycleCognitiveCycle.restore(snapshot)
        self.assertEqual(restored.snapshot(), snapshot)
        self.assertEqual(len(restored.interactions), 8)
        self.assertEqual(len(restored.lifecycle.events), 751)
        self.assertEqual(
            restored.ask("树属于动物吗？")["proofs"][0]["facts"][0]["evidence_ids"],
            [corrected["new_evidence_id"]],
        )

    def test_restore_rejects_tampered_historical_evidence_reference(self):
        cycle = LifecycleCognitiveCycle()
        first = cycle.observe("树属于植物。", "source-A")
        second = cycle.observe("树属于植物。", "source-B")
        cycle.ask("树属于植物吗？")

        snapshot = cycle.snapshot()
        fact = snapshot["interactions"][0]["result"]["proofs"][0]["facts"][0]
        fact["evidence_ids"] = [first["evidence_id"]]
        snapshot["interactions"][0]["evidence_ids"] = [first["evidence_id"]]
        self.assertNotEqual(first["evidence_id"], second["evidence_id"])

        with self.assertRaisesRegex(ValueError, "evidence ID summary does not match its proofs"):
            LifecycleCognitiveCycle.restore(snapshot)

    def test_restore_rejects_tampered_lifecycle_event_order(self):
        cycle = LifecycleCognitiveCycle()
        first = cycle.observe("树属于植物。", "source-A")
        cycle.retract(first["evidence_id"], "withdrawn")
        snapshot = cycle.snapshot()
        snapshot["lifecycle"]["events"][1]["sequence"] = 1

        with self.assertRaises(ValueError):
            LifecycleCognitiveCycle.restore(snapshot)

    def test_repeated_same_boundary_answers_remain_distinct_audit_events(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        answers = [cycle.ask("树属于植物吗？") for _ in range(5)]

        snapshot = cycle.snapshot()
        self.assertEqual(
            [event["sequence"] for event in snapshot["interactions"]],
            [1, 2, 3, 4, 5],
        )
        self.assertEqual(
            {event["lifecycle_event_sequence"] for event in snapshot["interactions"]},
            {1},
        )
        self.assertTrue(all(answer == answers[0] for answer in answers[1:]))
        self.assertEqual(
            len(LifecycleCognitiveCycle.restore(snapshot).interactions),
            5,
        )


if __name__ == "__main__":
    unittest.main()
