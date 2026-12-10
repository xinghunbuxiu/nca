"""Load teaching materials with an explicit student/teacher visibility boundary.

The student loader opens only the handout and assignment paths supplied by the
caller. Teacher references are loaded through a separate API and are never
attached to, serialized with, or exposed by StudentCourseMaterial.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
from pathlib import Path

from nca.cognition import Observation


@dataclass(frozen=True)
class StudentCourseMaterial:
    course_id: str
    handout: Observation
    assignment: Observation

    def validate(self) -> None:
        _required(self.course_id, "course_id")
        self.handout.validate()
        self.assignment.validate()
        if self.handout.source_id == self.assignment.source_id:
            raise ValueError("handout and assignment must retain distinct source identities")

    def snapshot(self) -> dict:
        """Return only learner-visible material; teacher references are not representable."""
        self.validate()
        return {
            "schema_version": 1,
            "course_id": self.course_id,
            "handout": asdict(self.handout),
            "assignment": asdict(self.assignment),
        }


@dataclass(frozen=True)
class TeacherReference:
    course_id: str
    answer_key: Observation

    def validate(self) -> None:
        _required(self.course_id, "course_id")
        self.answer_key.validate()


def load_student_course_material(
    course_id: str,
    handout_path: str | Path,
    assignment_path: str | Path,
) -> StudentCourseMaterial:
    """Read exactly two learner-facing files; this function never opens an answer key."""
    _required(course_id, "course_id")
    handout_file = Path(handout_path)
    assignment_file = Path(assignment_path)
    handout = _read_observation(
        f"{course_id}:handout", handout_file, f"{course_id}:student-handout"
    )
    assignment = _read_observation(
        f"{course_id}:assignment", assignment_file, f"{course_id}:student-assignment"
    )
    material = StudentCourseMaterial(course_id, handout, assignment)
    material.validate()
    return material


def load_teacher_reference(
    course_id: str,
    answer_key_path: str | Path,
) -> TeacherReference:
    """Teacher-only access path. Do not pass this object to a learner."""
    _required(course_id, "course_id")
    answer_key = _read_observation(
        f"{course_id}:answer-key", Path(answer_key_path), f"{course_id}:teacher-answer-key"
    )
    reference = TeacherReference(course_id, answer_key)
    reference.validate()
    return reference


def _read_observation(observation_id: str, path: Path, source_id: str) -> Observation:
    if not path.is_file():
        raise FileNotFoundError(path)
    content = path.read_text(encoding="utf-8")
    if not content.strip():
        raise ValueError(f"teaching material is empty: {path}")
    return Observation.create(observation_id, content, source_id, "text")


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
