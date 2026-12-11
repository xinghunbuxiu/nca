import tempfile
import unittest
from pathlib import Path

from experiments.evaluate_p01_student_diagnostic import run
from experiments.evaluate_zh_pinyin_p01 import run as run_association


class P01StudentDiagnosticTests(unittest.TestCase):
    def test_assignment_is_loaded_as_prompt_but_never_ingested_as_knowledge(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            handout = root / "handout.md"
            assignment = root / "assignment.md"
            handout.write_text("# 学生教材\na、o、e 是拼音符号。\n", encoding="utf-8")
            assignment.write_text("# 学生作业\n请辨认 a、o、e。\n", encoding="utf-8")

            result = run(handout, assignment)

        boundary = result["input_boundary"]
        self.assertTrue(boundary["student_handout_loaded"])
        self.assertTrue(boundary["student_assignment_loaded_as_prompt"])
        self.assertFalse(boundary["student_assignment_ingested_as_knowledge"])
        self.assertFalse(boundary["teacher_guide_loaded"])
        self.assertFalse(boundary["answer_key_loaded"])
        self.assertFalse(boundary["target_facts_injected"])
        self.assertEqual(result["assignment"]["learner_response_status"], "NOT_ATTEMPTED")
        self.assertEqual(result["assignment"]["learner_responses"], [])
        self.assertFalse(result["interpretation"]["assignment_performance_assessed"])
        self.assertFalse(result["interpretation"]["independent_recall_assessed"])

    def test_exact_retrieval_from_handout_is_not_independent_recall(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            handout = root / "handout.md"
            assignment = root / "assignment.md"
            handout.write_text("a属于普通话的单韵母。\n", encoding="utf-8")
            assignment.write_text("请回答问题。\n", encoding="utf-8")

            result = run(handout, assignment)

        self.assertEqual(result["questions"]["a"]["status"], "DIRECT")
        self.assertTrue(result["interpretation"]["within_source_retrieval_observed"])
        self.assertFalse(result["interpretation"]["independent_recall_assessed"])

    def test_real_p01_material_yields_three_atomic_handout_facts(self):
        result = run()
        self.assertEqual(result["aggregate"]["handout_parsed_count"], 3)
        self.assertEqual(result["aggregate"]["memory_fact_count"], 3)
        self.assertEqual(
            {item["subject"] for item in result["observations"]["handout"]["parsed"]},
            {"a", "o", "e"},
        )
        self.assertTrue(all(item["status"] == "DIRECT"
                            for item in result["questions"].values()))
        self.assertFalse(result["input_boundary"]["target_facts_injected"])
        self.assertEqual(result["assignment"]["learner_response_status"], "NOT_ATTEMPTED")
        self.assertEqual(result["aggregate"]["handout_not_learned_count"],
                         len(result["observations"]["handout"]["not_learned"]))

    def test_association_report_assertions_match_abstention_aware_metrics(self):
        result = run_association()
        self.assertTrue(result["passed"])
        self.assertTrue(all(result["assertions"].values()))
        self.assertEqual(result["heldout"]["correct_predictions"], 12)
        self.assertEqual(result["heldout"]["correct_abstentions"], 2)
        self.assertEqual(result["heldout"]["correct"], 14)
        self.assertEqual(result["heldout"]["coverage"], 12 / 14)

    def test_empty_or_missing_student_material_is_not_silently_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            handout = root / "handout.md"
            assignment = root / "assignment.md"
            handout.write_text(" ", encoding="utf-8")
            assignment.write_text("作业", encoding="utf-8")
            with self.assertRaises(ValueError):
                run(handout, assignment)


if __name__ == "__main__":
    unittest.main()
