"""Evidence-backed facts with append-only, explicit correction history."""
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
class FactRevision:
    revision_id: str
    subject: str
    relation: str
    previous_source: str
    replacement_source: str
    previous_object: str
    replacement_object: str
    previous_polarity: bool
    replacement_polarity: bool
    reason: str
    sequence: int
    # Optional for compatibility with schema-2 snapshots written before evidence links existed.
    previous_evidence: str = ""
    replacement_evidence: str = ""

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
_SENTENCE_SPLIT = re.compile(r"[。！？!?；;\n]+")
_CORRECTION_PREFIX = re.compile(r"^(?:(?:我)?刚才说错了|(?:我)?前面说错了|前面那个结论不准确|不对|更正|纠正|应该是|准确地说)[，,:：、]?\s*")

def is_correction_prefix(text: str) -> bool:
    """Return whether text begins with one of the explicit correction markers."""
    return bool(_CORRECTION_PREFIX.match(text.strip()))

_SUPPLEMENT_PREFIX = re.compile(r"^(?:另外|补充(?:一点|说明)?|还有|同时|再补充)[，,:：、]?\s*")
_NEGATION_CONTRAST = re.compile(r"^(?:不是|并非).{1,100}(?:而是|而应该是).{1,120}$")

def classify_revision_intent(text: str, prior_facts: Iterable[Fact] = ()) -> str:
    """Classify assertion framing without assuming that contradiction means correction."""
    value = text.strip()
    if is_correction_prefix(value):
        return "EXPLICIT_CORRECTION"
    if _SUPPLEMENT_PREFIX.match(value):
        return "SUPPLEMENT"
    if _NEGATION_CONTRAST.match(re.sub(r"[。！？!?]+$", "", value)):
        return "NEGATION_CONTRAST"
    parsed = parse_sentence(_CORRECTION_PREFIX.sub("", value), source="intent-probe")
    if parsed.fact is not None:
        fact = parsed.fact
        conflicts = [old for old in prior_facts if old.subject == fact.subject and old.relation == fact.relation and (old.object != fact.object or old.polarity != fact.polarity)]
        if conflicts:
            return "CONTRADICTION"
    return "INDEPENDENT_ASSERTION"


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
    if classify_intent(sentence).status != "DECLARATIVE":
        return None
    text = re.sub(r"[。！？!?；;，,]+$", "", sentence.strip()).strip()
    patterns = (re.compile(r"^(.+?)都属于(.+)$"), re.compile(r"^(.+?)都是(.+)$"))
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
    """Append-only fact archive plus explicit correction links and active view."""
    def __init__(self, facts: Iterable[Fact] = (), revisions: Iterable[FactRevision] = ()) -> None:
        self._facts: list[Fact] = []
        self._revisions: list[FactRevision] = []
        self._superseded_keys: set[tuple] = set()
        for fact in facts:
            self.add(fact)
        for revision in revisions:
            self.add_revision(revision)

    @property
    def facts(self) -> tuple[Fact, ...]:
        """Current effective facts; superseded evidence remains in all_facts."""
        return tuple(f for f in self._facts if f.key() not in self._superseded_keys)

    @property
    def all_facts(self) -> tuple[Fact, ...]:
        return tuple(self._facts)

    @property
    def revisions(self) -> tuple[FactRevision, ...]:
        return tuple(self._revisions)

    def add(self, fact: Fact) -> bool:
        if fact.key() in {item.key() for item in self._facts}:
            return False
        self._facts.append(fact)
        return True

    def add_revision(self, revision: FactRevision) -> bool:
        if revision.sequence != len(self._revisions) + 1:
            raise ValueError("revision sequence must be contiguous")
        previous = next((f for f in self._facts if f.source == revision.previous_source
                         and f.subject == revision.subject and f.relation == revision.relation
                         and f.object == revision.previous_object
                         and f.polarity == revision.previous_polarity
                         and (not revision.previous_evidence or f.evidence == revision.previous_evidence)), None)
        replacement = next((f for f in self._facts if f.source == revision.replacement_source
                            and f.subject == revision.subject and f.relation == revision.relation
                            and f.object == revision.replacement_object
                            and f.polarity == revision.replacement_polarity
                            and (not revision.replacement_evidence or f.evidence == revision.replacement_evidence)), None)
        if previous is None or replacement is None:
            raise ValueError("revision must reference archived previous and replacement facts")
        if previous.key() in self._superseded_keys:
            raise ValueError("cannot revise an already superseded fact")
        if revision.revision_id in {r.revision_id for r in self._revisions}:
            raise ValueError("duplicate revision_id")
        self._revisions.append(revision)
        self._superseded_keys.add(previous.key())
        return True

    def ingest(self, text: str, source: str = "user", evidence_override: str | None = None) -> list[ParseResult]:
        results = []
        # Keep sentence terminators in evidence text. Splitting with a lookbehind
        # preserves the exact observed sentence (including Chinese punctuation)
        # while still allowing adjacent sentences in one observation.
        for segment in re.split(r"(?<=[。！？!?；;])|(?<=\n)", text):
            segment = segment.strip()
            if not segment:
                continue
            # Preserve the comma immediately following a correction marker;
            # ordinary comma-separated clauses retain the prior splitting behavior.
            explicit_correction = classify_revision_intent(segment, self.facts) == "EXPLICIT_CORRECTION"
            # Preserve full punctuation only for correction evidence. Ordinary
            # facts keep the established normalized evidence format.
            ordinary_segment = re.sub(r"[。！？!?；;]+$", "", segment).strip()
            clauses = [segment] if explicit_correction else re.split(r"[，,]", ordinary_segment)
            for raw in clauses:
                raw = raw.strip()
                if not raw:
                    continue
                correction = _CORRECTION_PREFIX.match(raw) if classify_revision_intent(raw, self.facts) == "EXPLICIT_CORRECTION" else None
                parse_text = raw[correction.end():] if correction else raw
                coordinated = _coordinated_membership_facts(parse_text, source) if not correction else None
                parsed_facts = coordinated
                if parsed_facts is None:
                    parsed = parse_sentence(parse_text, source)
                    if parsed.fact is None:
                        results.append(ParseResult(parsed.status, None, parsed.reason))
                        continue
                    parsed_facts = (Fact(parsed.fact.subject, parsed.fact.relation, parsed.fact.object,
                                         parsed.fact.polarity, (evidence_override or (segment if correction else raw)), source),)
                for fact in parsed_facts:
                    self.add(fact)
                    if correction:
                        candidates = [old for old in self.facts
                                      if old.source != source and old.subject == fact.subject
                                      and old.relation == fact.relation
                                      and (old.object != fact.object or old.polarity != fact.polarity)]
                        if len(candidates) == 1:
                            old = candidates[0]
                            self.add_revision(FactRevision(
                                revision_id=f"revision:{len(self._revisions)+1}",
                                subject=fact.subject, relation=fact.relation,
                                previous_source=old.source, replacement_source=fact.source,
                                previous_object=old.object, replacement_object=fact.object,
                                previous_polarity=old.polarity, replacement_polarity=fact.polarity,
                                reason="EXPLICIT_USER_CORRECTION", sequence=len(self._revisions)+1,
                                previous_evidence=old.evidence, replacement_evidence=fact.evidence))
                    results.append(ParseResult("PARSED", fact, "explicit correction" if correction else "matched explicit template"))
        return results

    def query(self, subject: str, relation: str) -> dict:
        matches = [f for f in self.facts if f.subject == subject and f.relation == relation]
        if not matches:
            return {"status": "UNKNOWN", "answer": None, "evidence": []}
        values = {(f.object, f.polarity) for f in matches}
        if relation in _FUNCTIONAL_RELATIONS and len(values) > 1:
            return {"status": "CONFLICT", "answer": None, "evidence": [asdict(f) for f in matches]}
        answers = sorted({obj if polarity else f"不是{obj}" for obj, polarity in values})
        return {"status": "ANSWER", "answer": answers[0] if len(answers) == 1 else answers,
                "evidence": [asdict(f) for f in matches]}

    def answer_question(self, question: str) -> dict:
        q = question.strip().rstrip("？?。")
        patterns = [(re.compile(r"^(.+?)是什么$"), "是"),
                    (re.compile(r"^(.+?)位于哪里$"), "位于"),
                    (re.compile(r"^(.+?)出生于哪里$"), "出生于")]
        for pattern, relation in patterns:
            match = pattern.fullmatch(q)
            if match:
                return self.query(_clean(match.group(1)), relation)
        return {"status": "UNKNOWN", "answer": None, "evidence": [], "reason": "unsupported question form"}

    def save(self, path: str | Path) -> None:
        target = Path(path); target.parent.mkdir(parents=True, exist_ok=True)
        payload = {"schema_version": 2, "facts": [asdict(f) for f in self.all_facts],
                   "revisions": [asdict(r) for r in self.revisions]}
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "FactMemory":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("schema_version") == 1:
            return cls(Fact(**item) for item in payload.get("facts", []))
        if payload.get("schema_version") != 2:
            raise ValueError("unsupported fact memory schema version")
        return cls((Fact(**item) for item in payload.get("facts", [])),
                   (FactRevision(**item) for item in payload.get("revisions", [])))
