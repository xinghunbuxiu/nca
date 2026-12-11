"""Evidence-backed facts for a deliberately small Chinese sentence grammar."""
from __future__ import annotations
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
from typing import Iterable
from .intent import classify_intent

@dataclass(frozen=True)
class Fact:
    subject: str
    relation: str
    object: str
    polarity: bool
    evidence: str
    source: str
    def key(self):
        return (self.subject, self.relation, self.object, self.polarity, self.evidence, self.source)

@dataclass(frozen=True)
class ParseResult:
    status: str
    fact: Fact | None
    reason: str

_PATTERNS = [
    ("出生于", re.compile(r"^(.+?)出生于(.+)$"), True),
    ("发明", re.compile(r"^(.+?)发明了(.+)$"), True),
    ("位于", re.compile(r"^(.+?)位于(.+)$"), True),
    ("IS_A", re.compile(r"^(.+?)属于(.+)$"), True),
    ("REQUIRES", re.compile(r"^(.+?)不需要(.+)$"), False),
    ("REQUIRES", re.compile(r"^(.+?)需要(.+)$"), True),
    ("包含", re.compile(r"^(.+?)包含(.+)$"), True),
    ("首都是", re.compile(r"^(.+?)的首都是(.+)$"), True),
    ("是", re.compile(r"^(.+?)不是(.+)$"), False),
    ("是", re.compile(r"^(.+?)是(.+)$"), True),
]
_FUNCTIONAL_RELATIONS = {"是", "位于", "出生于", "首都是"}
_UNRESOLVED_ANAPHORS = {"它", "它们", "他", "他们", "她", "她们", "这", "这些", "那些"}
_SENTENCE_SPLIT = re.compile(r"[。！？!?；;，,\n]+")

def _clean(value: str) -> str:
    return value.strip(" ，,：:的 ").strip()

def parse_sentence(sentence: str, source: str = "user") -> ParseResult:
    original = sentence.strip()
    intent = classify_intent(original)
    if intent.status != "DECLARATIVE":
        status = "AMBIGUOUS" if intent.status == "AMBIGUOUS" else "UNSUPPORTED"
        return ParseResult(status, None, intent.reason)
    text = re.sub(r"[。！？!?；;]+$", "", original).strip()
    if text.startswith("不是"):
        return ParseResult("UNSUPPORTED", None, "negative copula has no explicit subject")
    for relation, pattern, polarity in _PATTERNS:
        match = pattern.fullmatch(text)
        if not match:
            continue
        subject, obj = (_clean(match.group(1)), _clean(match.group(2)))
        if not subject or not obj or len(subject) > 80 or len(obj) > 120:
            return ParseResult("UNSUPPORTED", None, "empty or oversized argument")
        if subject in _UNRESOLVED_ANAPHORS:
            return ParseResult("AMBIGUOUS", None, "anaphoric subject requires unresolved context")
        return ParseResult("PARSED", Fact(subject, relation, obj, polarity, original, source),
                           "matched explicit template")
    return ParseResult("UNSUPPORTED", None, "no supported sentence pattern")

def _coordinated_membership_facts(sentence: str, source: str) -> tuple[Fact, ...] | None:
    """Expand an explicit coordinated-subject membership statement into atomic facts."""
    if classify_intent(sentence).status != "DECLARATIVE":
        return None
    text = re.sub(r"[。！？!?；;，,]+$", "", sentence.strip()).strip()
    patterns = (
        re.compile(r"^(.+?)都属于(.+)$"),
        re.compile(r"^(.+?)都是(.+)$"),
    )
    for pattern in patterns:
        match = pattern.fullmatch(text)
        if not match:
            continue
        raw_subjects, raw_object = match.groups()
        subjects = [part.strip() for part in re.split(r"[、]|和|与", raw_subjects) if part.strip()]
        obj = _clean(raw_object)
        if len(subjects) < 2 or not obj or any(len(item) > 80 for item in subjects) or len(obj) > 120:
            return None
        return tuple(Fact(item, "IS_A", obj, True, sentence.strip(), source) for item in subjects)
    return None


class FactMemory:
    def __init__(self, facts: Iterable[Fact] = ()) -> None:
        self._facts: list[Fact] = []
        for fact in facts:
            self.add(fact)

    @property
    def facts(self) -> tuple[Fact, ...]:
        return tuple(self._facts)

    def add(self, fact: Fact) -> bool:
        if fact.key() in {item.key() for item in self._facts}:
            return False
        self._facts.append(fact)
        return True

    def ingest(self, text: str, source: str = "user") -> list[ParseResult]:
        results = []
        for sentence in _SENTENCE_SPLIT.split(text):
            if not sentence.strip():
                continue
            coordinated = _coordinated_membership_facts(sentence, source)
            if coordinated is not None:
                for fact in coordinated:
                    results.append(ParseResult("PARSED", fact, "expanded explicit coordinated membership"))
                    self.add(fact)
                continue
            result = parse_sentence(sentence, source)
            results.append(result)
            if result.fact is not None:
                self.add(result.fact)
        return results

    def query(self, subject: str, relation: str) -> dict:
        matches = [f for f in self._facts if f.subject == subject and f.relation == relation]
        if not matches:
            return {"status": "UNKNOWN", "answer": None, "evidence": []}
        values = {(f.object, f.polarity) for f in matches}
        if relation in _FUNCTIONAL_RELATIONS and len(values) > 1:
            return {"status": "CONFLICT", "answer": None,
                    "evidence": [asdict(f) for f in matches]}
        answers = sorted({obj if polarity else f"不是{obj}" for obj, polarity in values})
        return {"status": "ANSWER", "answer": answers[0] if len(answers) == 1 else answers,
                "evidence": [asdict(f) for f in matches]}

    def answer_question(self, question: str) -> dict:
        q = question.strip().rstrip("？?。")
        patterns = [
            (re.compile(r"^(.+?)是什么$"), "是"),
            (re.compile(r"^(.+?)位于哪里$"), "位于"),
            (re.compile(r"^(.+?)出生于哪里$"), "出生于"),
        ]
        for pattern, relation in patterns:
            match = pattern.fullmatch(q)
            if match:
                return self.query(_clean(match.group(1)), relation)
        return {"status": "UNKNOWN", "answer": None, "evidence": [],
                "reason": "unsupported question form"}

    def save(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {"schema_version": 1, "facts": [asdict(f) for f in self._facts]}
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "FactMemory":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("schema_version") != 1:
            raise ValueError("unsupported fact memory schema version")
        return cls(Fact(**item) for item in payload.get("facts", []))
