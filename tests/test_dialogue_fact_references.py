import unittest

from nca.dialogue import DialogueSession


class DialogueFactReferenceTests(unittest.TestCase):
    def test_second_fact_lookup_returns_archive_fact_and_evidence(self):
        session = DialogueSession("fact-reference")
        session.respond("猫属于动物。猫需要水。")
        result = session.respond("第二条事实是什么？")
        self.assertEqual(result["route"], "FACT_REFERENCE_LOOKUP")
        self.assertEqual(result["cognition"]["status"], "DIRECT_FACT_REFERENCE")
        self.assertEqual(result["cognition"]["fact_status"], "ACTIVE")
        self.assertEqual(result["cognition"]["sequence"], 2)
        self.assertEqual(result["cognition"]["evidence"], "猫需要水。")
        self.assertIn("猫—需要—水", result["reply"])

    def test_missing_fact_ordinal_is_reported_without_substitution(self):
        session = DialogueSession("fact-reference-missing")
        session.respond("猫属于动物。")
        result = session.respond("第3条结论是什么？")
        self.assertEqual(result["route"], "FACT_REFERENCE_LOOKUP")
        self.assertEqual(result["cognition"]["status"], "FACT_REFERENCE_NOT_FOUND")
        self.assertEqual(result["cognition"]["available_fact_count"], 1)

    def test_ordinal_correction_targets_exact_archived_fact(self):
        session = DialogueSession("ordinal-correction")
        first = session.respond("猫属于动物。猫需要水。")
        pending = session.respond("第二条事实不对")
        self.assertEqual(pending["cognition"]["status"], "CORRECTION_TARGET_PENDING")
        self.assertEqual(session.pending_correction, {"ordinal": 2})
        corrected = session.respond("猫需要空气。")
        self.assertEqual(corrected["cognition"]["status"], "FACT_REVISED")
        self.assertIsNone(session.pending_correction)
        self.assertEqual(len(session.cycle.memory.all_facts), 3)
        self.assertEqual(len(session.cycle.memory.facts), 2)
        revision = session.cycle.memory.revisions[0]
        self.assertEqual(revision.previous_source, first["user_turn_id"])
        self.assertEqual(revision.previous_evidence, "猫需要水。")
        self.assertEqual(revision.replacement_source, corrected["user_turn_id"])
        self.assertEqual(revision.replacement_evidence, "猫需要空气。")
        self.assertEqual(revision.reason, "EXPLICIT_ORDINAL_CORRECTION")

    def test_pending_ordinal_correction_survives_snapshot_restore(self):
        session = DialogueSession("ordinal-correction-restore")
        session.respond("猫属于动物。猫需要水。")
        session.respond("第二个结论不对")
        restored = DialogueSession.restore(session.snapshot())
        self.assertEqual(restored.pending_correction, {"ordinal": 2})
        result = restored.respond("猫需要空气。")
        self.assertEqual(result["cognition"]["status"], "FACT_REVISED")
        self.assertEqual(len(restored.cycle.memory.revisions), 1)

    def test_ordinal_correction_rejects_subject_or_relation_mismatch(self):
        session = DialogueSession("ordinal-correction-mismatch")
        session.respond("猫属于动物。猫需要水。")
        session.respond("第二条事实不对")
        result = session.respond("狗属于动物。")
        self.assertEqual(result["cognition"]["status"], "REPLACEMENT_TARGET_MISMATCH")
        self.assertEqual(session.pending_correction, {"ordinal": 2})
        self.assertEqual(len(session.cycle.memory.revisions), 0)
        self.assertEqual(len(session.cycle.memory.facts), 2)

    def test_ordinal_correction_does_not_guess_missing_target(self):
        session = DialogueSession("ordinal-correction-missing")
        session.respond("猫属于动物。")
        result = session.respond("第3条结论不对")
        self.assertEqual(result["cognition"]["status"], "FACT_REFERENCE_NOT_FOUND")
        self.assertIsNone(session.pending_correction)
        self.assertEqual(len(session.cycle.memory.revisions), 0)

    def test_pending_ordinal_target_is_not_reused_after_it_is_superseded(self):
        session = DialogueSession("ordinal-correction-stale")
        session.respond("猫需要水。")
        session.respond("第一条事实不对")
        target = session.cycle.memory.all_facts[0]
        session.cycle.observe("不对，猫需要空气。", source="external-correction")
        result = session.respond("猫需要氧气。")
        self.assertEqual(result["cognition"]["status"], "CORRECTION_TARGET_UNAVAILABLE")
        self.assertEqual(len(session.cycle.memory.revisions), 1)
        self.assertIsNone(session.pending_correction)

    def test_pending_ordinal_target_survives_unrelated_turn_without_guessing(self):
        session = DialogueSession("ordinal-correction-unrelated")
        session.respond("猫需要水。")
        session.respond("第一条事实不对")
        result = session.respond("今天天气不错。")
        self.assertEqual(result["cognition"]["status"], "NEEDS_REPLACEMENT")
        self.assertEqual(session.pending_correction, {"ordinal": 1})
        self.assertEqual(len(session.cycle.memory.revisions), 0)

    def test_ordinal_correction_rejects_unchanged_replacement(self):
        session = DialogueSession("ordinal-correction-unchanged")
        session.respond("猫需要水。")
        session.respond("第一条事实不对")
        result = session.respond("猫需要水。")
        self.assertEqual(result["cognition"]["status"], "NO_CHANGE")
        self.assertEqual(len(session.cycle.memory.revisions), 0)
        self.assertEqual(session.pending_correction, {"ordinal": 1})

    def test_fact_reference_does_not_change_archive_or_active_memory(self):
        session = DialogueSession("fact-reference-readonly")
        session.respond("猫属于动物。猫需要水。")
        before_archive = session.cycle.memory.all_facts
        before_active = session.cycle.memory.facts
        session.respond("第二条事实是什么？")
        self.assertEqual(session.cycle.memory.all_facts, before_archive)
        self.assertEqual(session.cycle.memory.facts, before_active)


if __name__ == "__main__":
    unittest.main()
