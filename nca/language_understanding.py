"""A small compositional Chinese sentence-understanding prototype.

This is an inspectable grammar/lexicon baseline, not a trained language model.
It builds semantic frames from lexical entries and compositional patterns, and
keeps explicit uncertainty when the input is outside its current coverage.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Iterable


@dataclass(frozen=True)
class LexicalEntry:
    surface: str
    category: str
    semantic_type: str

    def __post_init__(self) -> None:
        if not self.surface or not self.category or not self.semantic_type:
            raise ValueError("lexical entry fields must be non-empty")


@dataclass(frozen=True)
class Token:
    surface: str
    category: str
    semantic_type: str
    start: int
    end: int


@dataclass(frozen=True)
class SemanticFrame:
    kind: str
    predicate: str
    roles: tuple[tuple[str, str | None], ...]
    polarity: bool
    modifiers: tuple[str, ...]
    temporal: str | None
    aspect: str | None
    evidence_text: str


@dataclass(frozen=True)
class DiscourseRelation:
    relation: str
    source_clause: str
    target_clause: str
    marker: str
    interpretation: str


@dataclass(frozen=True)
class UnderstandingResult:
    status: str
    original_text: str
    tokens: tuple[Token, ...]
    frames: tuple[SemanticFrame, ...]
    discourse_relations: tuple[DiscourseRelation, ...]
    unknown_segments: tuple[str, ...]
    explanation: str

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "original_text": self.original_text,
            "tokens": [asdict(item) for item in self.tokens],
            "frames": [
                {**asdict(item), "roles": dict(item.roles), "modifiers": list(item.modifiers)}
                for item in self.frames
            ],
            "discourse_relations": [asdict(item) for item in self.discourse_relations],
            "unknown_segments": list(self.unknown_segments),
            "explanation": self.explanation,
        }


_DEFAULT_ENTRIES = (
    ("我们", "PRONOUN", "FIRST_PERSON_PLURAL"), ("你们", "PRONOUN", "SECOND_PERSON_PLURAL"),
    ("他们", "PRONOUN", "THIRD_PERSON_PLURAL"), ("她们", "PRONOUN", "THIRD_PERSON_PLURAL"),
    ("今天", "TIME", "CURRENT_DAY"), ("昨天", "TIME", "PREVIOUS_DAY"),
    ("明天", "TIME", "NEXT_DAY"), ("非常", "DEGREE", "HIGH_DEGREE"),
    ("有点", "DEGREE", "LOW_DEGREE"), ("因为", "CONNECTIVE", "REASON_MARKER"),
    ("但是", "CONNECTIVE", "CONTRAST_MARKER"), ("所以", "CONNECTIVE", "RESULT_MARKER"),
    ("苹果", "NOUN", "FOOD_FRUIT"), ("科学", "NOUN", "KNOWLEDGE_DOMAIN"),
    ("过年", "EVENT", "FESTIVAL_EVENT"), ("高兴", "ADJECTIVE", "POSITIVE_EMOTION"),
    ("开心", "ADJECTIVE", "POSITIVE_EMOTION"), ("难过", "ADJECTIVE", "NEGATIVE_EMOTION"),
    ("生气", "ADJECTIVE", "NEGATIVE_EMOTION"), ("喜欢", "VERB", "PREFERENCE_RELATION"),
    ("帮助", "VERB", "HELP_ACTION"), ("吃", "VERB", "EAT_ACTION"),
    ("爱", "VERB", "AFFECTION_OR_PREFERENCE"), ("我", "PRONOUN", "FIRST_PERSON_SINGULAR"),
    ("你", "PRONOUN", "SECOND_PERSON_SINGULAR"), ("他", "PRONOUN", "THIRD_PERSON_SINGULAR"),
    ("她", "PRONOUN", "THIRD_PERSON_SINGULAR"), ("梨", "NOUN", "FOOD_FRUIT"),
    ("饭", "NOUN", "FOOD"), ("好", "DEGREE", "HIGH_DEGREE"),
    ("很", "DEGREE", "HIGH_DEGREE"), ("不", "NEGATION", "NEGATIVE_POLARITY"),
    ("没", "NEGATION", "NEGATIVE_POLARITY"), ("快要", "ASPECT", "IMMINENT_FUTURE"),
    ("过", "ASPECT", "EXPERIENTIAL_ASPECT"), ("了", "ASPECT", "CHANGE_OR_COMPLETION"),
    ("但", "CONNECTIVE", "CONTRAST_MARKER"),
)


class ChineseLexicon:
    """A small extensible lexicon; entries are vocabulary, not learned meanings."""

    def __init__(self, entries: Iterable[LexicalEntry] | None = None) -> None:
        self._entries: dict[str, LexicalEntry] = {}
        for surface, category, semantic_type in _DEFAULT_ENTRIES:
            self.add(LexicalEntry(surface, category, semantic_type))
        for entry in entries or ():
            self.add(entry)

    @property
    def entries(self) -> tuple[LexicalEntry, ...]:
        return tuple(self._entries[key] for key in sorted(self._entries))

    def add(self, entry: LexicalEntry) -> None:
        if not isinstance(entry, LexicalEntry):
            raise TypeError("entry must be a LexicalEntry")
        existing = self._entries.get(entry.surface)
        if existing is not None and existing != entry:
            raise ValueError(f"conflicting lexical entry: {entry.surface}")
        self._entries[entry.surface] = entry

    def scan(self, text: str) -> tuple[Token, ...]:
        """Longest-known-match scan; unknown runs are retained as UNKNOWN tokens."""
        surfaces = sorted(self._entries, key=lambda item: (-len(item), item))
        tokens: list[Token] = []
        index = 0
        while index < len(text):
            if text[index].isspace() or text[index] in "，,。！？!?；;：:":
                index += 1
                continue
            match = next((word for word in surfaces if text.startswith(word, index)), None)
            if match is None:
                end = index + 1
                while end < len(text) and not text[end].isspace() and text[end] not in "，,。！？!?；;：:":
                    if any(text.startswith(word, end) for word in surfaces):
                        break
                    end += 1
                tokens.append(Token(text[index:end], "UNKNOWN", "UNKNOWN", index, end))
                index = end
                continue
            entry = self._entries[match]
            tokens.append(Token(match, entry.category, entry.semantic_type, index, index + len(match)))
            index += len(match)
        return tuple(tokens)


_PRONOUNS = ("我们", "你们", "他们", "她们", "我", "你", "他", "她")
_EMOTIONS = ("高兴", "开心", "难过", "生气")
_DEGREES = ("非常", "有点", "好", "很")
_RELATIONS = ("喜欢", "爱")
_ACTIONS = ("帮助", "吃")


class SentenceUnderstandingModel:
    """Compose a bounded set of Chinese constructions into inspectable frames."""

    def __init__(self, lexicon: ChineseLexicon | None = None) -> None:
        self.lexicon = lexicon or ChineseLexicon()

    def understand(self, text: str) -> UnderstandingResult:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string")
        original = text.strip()
        tokens = self.lexicon.scan(original)
        clauses, connector = self._split_discourse(original)
        frames: list[SemanticFrame] = []
        unknown: list[str] = []
        for clause in clauses:
            frame, _reason = self._parse_clause(clause)
            if frame is None and frames:
                previous_roles = dict(frames[-1].roles)
                inherited_subject = previous_roles.get("experiencer") or previous_roles.get("agent")
                if inherited_subject and re.match(r"^(?:喜欢|爱|帮助|吃)", clause):
                    frame, _reason = self._parse_clause(inherited_subject + clause)
                    if frame is not None:
                        from dataclasses import replace
                        frame = replace(frame, evidence_text=clause)
            if frame is None:
                unknown.append(clause)
            else:
                frames.append(frame)
        relations: list[DiscourseRelation] = []
        if connector and len(clauses) == 2 and len(frames) == 2:
            marker, relation, interpretation = connector
            if relation == "CAUSE_EXPLANATION":
                source_clause, target_clause = clauses[1], clauses[0]
            else:
                source_clause, target_clause = clauses[0], clauses[1]
            relations.append(DiscourseRelation(
                relation, source_clause, target_clause, marker, interpretation
            ))
        if unknown and frames:
            status = "PARTIAL"
            explanation = "Only supported clauses were composed; unsupported clauses remain unresolved."
        elif unknown:
            status = "UNKNOWN"
            explanation = "No supported compositional construction was found."
        else:
            status = "UNDERSTOOD"
            explanation = "All clauses matched supported lexical and compositional constructions."
        return UnderstandingResult(
            status, original, tokens, tuple(frames), tuple(relations),
            tuple(unknown), explanation,
        )

    @staticmethod
    def _split_discourse(text: str):
        patterns = (
            ("因为", "CAUSE_EXPLANATION", "The speaker presents the following clause as a reason."),
            ("但是", "CONTRAST", "The clauses are explicitly contrasted."),
            ("但", "CONTRAST", "The clauses are explicitly contrasted."),
            ("所以", "RESULT", "The second clause is presented as a result."),
        )
        for marker, relation, interpretation in patterns:
            if marker in text:
                left, right = text.split(marker, 1)
                left, right = left.strip(" ，,。"), right.strip(" ，,。")
                if left and right and marker not in right:
                    return (left, right), (marker, relation, interpretation)
        pieces = [part.strip(" ，,。") for part in re.split(r"[，,。！？!?；;]+", text) if part.strip(" ，,。")]
        if len(pieces) == 2:
            return tuple(pieces), None
        return (text.strip(" ，,。"),), None

    def _parse_clause(self, clause: str):
        text = clause.strip(" ，,。")
        if not text:
            return None, "empty clause"

        match = re.fullmatch(r"快要(.+?)了?", text)
        if match and match.group(1) == "过年":
            return SemanticFrame(
                "EVENT_EXPECTATION", "过年", (("event", "过年"),), True,
                ("IMMINENT_FUTURE",), None,
                "CHANGE_OR_COMPLETION" if text.endswith("了") else None, text,
            ), None

        emotion_words = tuple(
            entry.surface for entry in self.lexicon.entries
            if entry.category == "ADJECTIVE" and "EMOTION" in entry.semantic_type
        )
        emotion_pattern = "|".join(map(re.escape, sorted(emotion_words, key=len, reverse=True)))
        degree_pattern = "|".join(map(re.escape, _DEGREES))
        pronoun_pattern = "|".join(map(re.escape, _PRONOUNS))
        match = re.fullmatch(
            rf"(?:(?P<experiencer>{pronoun_pattern}))?"
            rf"(?:(?P<time>今天|昨天|明天))?"
            rf"(?:(?P<degree>{degree_pattern}))?"
            rf"(?P<emotion>{emotion_pattern})", text,
        )
        if match:
            experiencer, time = match.group("experiencer"), match.group("time")
            degree, emotion = match.group("degree"), match.group("emotion")
            return SemanticFrame(
                "STATE", emotion, (("experiencer", experiencer), ("state", emotion)), True,
                (("DEGREE:" + degree,) if degree else ()), time, None, text,
            ), None

        match = re.fullmatch(
            rf"(?P<subject>{pronoun_pattern})(?P<negation>不|没)?"
            rf"(?P<predicate>{'|'.join(map(re.escape, _RELATIONS))})(?P<object>.+)", text,
        )
        if match:
            subject, negation = match.group("subject"), match.group("negation")
            predicate, obj = match.group("predicate"), match.group("object")
            if obj.startswith(("吃", "帮助")):
                kind = "PREFERENCE_FOR_ACTION"
                roles = (("experiencer", subject), ("relation", predicate), ("preferred_action", obj))
            elif obj in _PRONOUNS or any(obj.startswith(noun) for noun in ("苹果", "梨", "饭", "科学")):
                kind = "AFFECTIVE_RELATION" if predicate == "爱" else "PREFERENCE_RELATION"
                roles = (("experiencer", subject), ("relation", predicate), ("target", obj))
            else:
                return None, "unrecognized relation object"
            return SemanticFrame(
                kind, predicate, roles, negation is None,
                (("NEGATED",) if negation else ()), None, None, text,
            ), None

        match = re.fullmatch(
            rf"(?P<subject>{pronoun_pattern})(?P<negation>不|没)?"
            rf"(?P<action>{'|'.join(map(re.escape, _ACTIONS))})"
            rf"(?P<aspect>过)?(?P<object>{pronoun_pattern}|苹果|梨|饭)", text,
        )
        if match:
            subject, action, obj = match.group("subject"), match.group("action"), match.group("object")
            aspect, negation = match.group("aspect"), match.group("negation")
            return SemanticFrame(
                "ACTION", action, (("agent", subject), ("patient", obj)), negation is None,
                (("NEGATED",) if negation else ()), None,
                "EXPERIENTIAL_ASPECT" if aspect else None, text,
            ), None
        return None, "unsupported construction"


__all__ = [
    "ChineseLexicon", "DiscourseRelation", "LexicalEntry", "SemanticFrame",
    "SentenceUnderstandingModel", "Token", "UnderstandingResult",
]
