"""Finite copula-shape assessment; no semantic or truth inference."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class CopulaAssessment:
    status: str
    reason: str

_EXPLICIT_RELATIONS = ("的首都是", "位于", "属于", "包含", "需要", "出生于", "发明了")

def assess_copula(sentence: str) -> CopulaAssessment:
    text = sentence.strip().rstrip("。！？!?；;")
    if not text:
        return CopulaAssessment("NOT_APPLICABLE", "empty input")
    if any(token in text for token in _EXPLICIT_RELATIONS):
        return CopulaAssessment("EXPLICIT_RELATION", "explicit relation phrase takes precedence")
    if "不是" in text:
        return CopulaAssessment("NEGATED_NOMINAL_NEEDS_CONTEXT", "negative nominal copula needs context")
    match = re.fullmatch(r"(.+?)是(.+)", text)
    if not match:
        return CopulaAssessment("NOT_APPLICABLE", "no supported copula shape")
    predicate = match.group(2).strip()
    if predicate.endswith("的") and len(predicate) > 1:
        return CopulaAssessment("PROPERTY_CANDIDATE", "predicate has bounded adjective-like 的 ending")
    return CopulaAssessment("NOMINAL_NEEDS_CONTEXT", "nominal predicate may express class membership or identity")
