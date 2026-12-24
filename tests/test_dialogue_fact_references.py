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
