import json
from dataclasses import replace
import tempfile
import unittest
from pathlib import Path

from nca.teaching_materials import (
    load_student_course_material,
    load_teacher_reference,
)


class TeachingMaterialBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.handout = self.root / "student.md"
        self.assignment = self.root / "assignment.md"
        self.answer_key = self.root / "teacher-only.md"
        self.handout.write_text("# 学生教材\na、o、e 是本课符号。", encoding="utf-8")
        self.assignment.write_text("# 学生作业\n1. 识别本课符号。", encoding="utf-8")
        self.answer_key.write_text(
            "# 教师答案\n答案密钥：TEACHER-SECRET-ANSWER", encoding="utf-8"
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_student_loader_exposes_only_student_material(self):
        student = load_student_course_material(
            "ZH-PY-P01-AOE", self.handout, self.assignment
        )
        snapshot = student.snapshot()
        serialized = json.dumps(snapshot, ensure_ascii=False)
        self.assertIn("学生教材", serialized)
        self.assertIn("学生作业", serialized)
        self.assertNotIn("TEACHER-SECRET-ANSWER", serialized)
        self.assertEqual(set(snapshot), {
            "schema_version", "course_id", "handout", "assignment"
        })

    def test_teacher_reference_uses_separate_explicit_loader(self):
        teacher = load_teacher_reference("ZH-PY-P01-AOE", self.answer_key)
        self.assertIn("TEACHER-SECRET-ANSWER", teacher.answer_key.content)
        student = load_student_course_material(
            "ZH-PY-P01-AOE", self.handout, self.assignment
        )
        self.assertNotIn("answer_key", student.snapshot())

    def test_student_loader_does_not_require_teacher_answer_key(self):
        self.answer_key.unlink()
        student = load_student_course_material(
            "ZH-PY-P01-AOE", self.handout, self.assignment
        )
        self.assertEqual(student.course_id, "ZH-PY-P01-AOE")

    def test_missing_student_material_fails_instead_of_falling_back(self):
        with self.assertRaises(FileNotFoundError):
            load_student_course_material(
                "ZH-PY-P01-AOE", self.root / "missing.md", self.assignment
            )

    def test_material_hash_detects_mutation(self):
        student = load_student_course_material(
            "ZH-PY-P01-AOE", self.handout, self.assignment
        )
        changed = replace(student.handout, content="# 已修改")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            changed.validate()


if __name__ == "__main__":
    unittest.main()
