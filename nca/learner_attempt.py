"""Evidence-bounded learner attempts over the existing symbolic cognition cycle.

This adapter does not interpret arbitrary natural-language exercises. It only
answers question forms already supported by CognitiveCycle and distinguishes
an unsupported prompt from a recognized question with unknown evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib

from nca.cognitive_cycle import CognitiveCycle
from nca.teaching import Exercise


@dataclass(frozen=True)
class LearnerAttemptResult:
    exercise_id: str
    prompt: str
    prompt_sha256: str
    prompt_status: str
    response_type: str | None
    content: str | None
    response_sha256: str | None
    evidence: tuple[dict, ...]
    attempted_at: str

    def validate(self) -> None:
        if not self.exercise_id.strip() or not self.prompt.strip():
            raise ValueError("exercise identity and prompt must be non-empty")
        if self.prompt_status not in {"SUPPORTED", "UNSUPPORTED_PROMPT"}:
            raise ValueError("unsupported prompt_status")
        if self.response_type not in {None, "ANSWER", "UNSURE", "QUESTION"}:
            raise ValueError("unsupported response_type")
        if self.prompt_status == "UNSUPPORTED_PROMPT":
            if self.response_type is not None or self.content is not None:
                raise ValueError("unsupported prompts must not contain a fabricated response")
        elif self.response_type is None or not self.content:
            raise ValueError("supported prompts require an explicit learner response")
        expected = hashlib.sha256(self.prompt.encode("utf-8")).hexdigest()
        if self.prompt_sha256 != expected:
            raise ValueError("prompt hash does not match original prompt")
        if self.content is None:
            if self.response_sha256 is not None:
                raise ValueError("missing response cannot have a response hash")
        elif self.response_sha256 != hashlib.sha256(self.content.encode("utf-8")).hexdigest():
            raise ValueError("response hash does not match original response")
        if not self.attempted_at:
            raise ValueError("attempted_at must be recorded")


class LearnerAttempt:
    """Turn one Exercise into an auditable, strictly evidence-backed attempt."""

    def __init__(self, cycle: CognitiveCycle) -> None:
        if not isinstance(cycle, CognitiveCycle):
            raise ValueError("cycle must be a CognitiveCycle")
        self.cycle = cycle

    def attempt(self, exercise: Exercise) -> LearnerAttemptResult:
        exercise.validate()
        result = self.cycle.ask(exercise.prompt)
        status = result.get("status")
        evidence = tuple(
            proof for proof in result.get("proofs", [])
            if isinstance(proof, dict)
        )
        response_type: str | None
        content: str | None
        prompt_status: str

        if status == "UNKNOWN" and (
            result.get("subject") is None
            or result.get("relation") is None
            or result.get("object") is None
        ):
            prompt_status = "UNSUPPORTED_PROMPT"
            response_type = None
            content = None
        else:
            prompt_status = "SUPPORTED"
            if status == "UNKNOWN":
                response_type = "UNSURE"
                content = "我理解了这个问题，但当前记忆中没有足够证据回答。"
            elif status == "CONFLICT":
                response_type = "QUESTION"
                content = "我找到的证据存在冲突，请教师帮助核对。"
            elif status in {"DIRECT", "DERIVED"}:
                response_type = "ANSWER"
                content = "是。" if result.get("polarity") is True else "不是。"
            else:
                # Unknown engine states are not silently converted into answers.
                prompt_status = "UNSUPPORTED_PROMPT"
                response_type = None
                content = None

        attempted_at = datetime.now(timezone.utc).isoformat()
        prompt_hash = hashlib.sha256(exercise.prompt.encode("utf-8")).hexdigest()
        response_hash = (
            hashlib.sha256(content.encode("utf-8")).hexdigest()
            if content is not None else None
        )
        record = LearnerAttemptResult(
            exercise_id=exercise.exercise_id,
            prompt=exercise.prompt,
            prompt_sha256=prompt_hash,
            prompt_status=prompt_status,
            response_type=response_type,
            content=content,
            response_sha256=response_hash,
            evidence=evidence,
            attempted_at=attempted_at,
        )
        record.validate()
        return record
