import tempfile
import unittest
from pathlib import Path

from experiments.evaluate_p01_student_diagnostic import run


class P01StudentDiagnosticTests(unittest.TestCase):
    def test_probe_uses_only_student_material_and_does_not_inject_answers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            handout = root / "handout.md"
            assignment = root / "assignment.md"
            handout.write_text("# 学生教材\\na、o、e 是拼音符号。\\n", encoding="utf-8")
            assignment.write_text("# 学生作业\\n请辨认 a、o、e。\\n", encoding="utf-8")

            result = run(handout, assignment)

        boundary = result["input_boundary"]
        self.assertTrue(boundary["student_handout_loaded"])
        self.assertTrue(boundary["student_assignment_loaded"])
        self.assertFalse(boundary["teacher_guide_loaded"])
        self.assertFalse(boundary["answer_key_loaded"])
        self.assertFalse(boundary["target_facts_injected"])
        self.assertEqual(set(result["questions"]), {"a", "o", "e"})
        self.assertTrue(result["interpretation"]["supported_question_grammar_used"])
        self.assertTrue(all(item["status"] == "UNKNOWN"
                            for item in result["questions"].values()))
        self.assertFalse(result["interpretation"]["has_recall_evidence"])

    def test_supported_question_grammar_can_retrieve_an_observed_fact(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            handout = root / "handout.md"
            assignment = root / "assignment.md"
            handout.write_text("a属于单韵母。\\n", encoding="utf-8")
            assignment.write_text("请回答问题。\\n", encoding="utf-8")

            result = run(handout, assignment)

        self.assertEqual(result["questions"]["a"]["status"], "DIRECT")
        self.assertTrue(result["interpretation"]["has_recall_evidence"])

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
