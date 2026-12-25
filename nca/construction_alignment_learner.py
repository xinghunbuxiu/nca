"""Self-supervised construction alignment from repeated entity pairs.

No agent/patient labels are supplied. Canonical argument order is bootstrapped
from observed predicate-crossing frames, then aligned construction signatures
are learned from repeated entity pairs. This is a narrow research prototype.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
from typing import Mapping, Sequence


@dataclass(frozen=True)
class Mention:
    surface: str
    start: int
    end: int


@dataclass(frozen=True)
class ConstructionObservation:
    observation_id: str
    raw_text: str
    predicate: str
    predicate_start: int
    predicate_end: int
    observed_arguments: tuple[Mention, Mention]
    signature: str

    def to_dict(self) -> dict:
        value = asdict(self)
        value["observed_arguments"] = [asdict(x) for x in self.observed_arguments]
        return value


class ConstructionAlignmentLearner:
    """Learn argument-order transformations from repeated, unlabeled entity pairs."""

    def __init__(self, *, min_alignment_pairs: int = 2) -> None:
        if type(min_alignment_pairs) is not int or min_alignment_pairs < 1:
            raise ValueError("min_alignment_pairs must be a positive integer")
        self.min_alignment_pairs = min_alignment_pairs
        self._predicates: tuple[str, ...] = ()
        self._arguments: tuple[str, ...] = ()
        self._pattern_orientation: dict[tuple[str, str], dict] = {}
        self._training_observations: tuple[ConstructionObservation, ...] = ()
        self._fitted = False

    @staticmethod
    def _validate(values: Sequence[str], name: str) -> tuple[str, ...]:
        if isinstance(values, (str, bytes)) or not isinstance(values, Sequence) or not values:
            raise ValueError(f"{name} must be a non-empty sequence")
        result = tuple(values)
        if any(not isinstance(x, str) or not x for x in result) or len(set(result)) != len(result):
            raise ValueError(f"{name} must contain unique non-empty strings")
        return result

    @staticmethod
    def _mentions(text: str, candidates: tuple[str, ...]) -> list[Mention]:
        found = []
        for surface in candidates:
            start = 0
            while True:
                pos = text.find(surface, start)
                if pos < 0:
                    break
                found.append(Mention(surface, pos, pos + len(surface)))
                start = pos + 1
        # Longest-first overlap resolution, then restore source order.
        selected = []
        for item in sorted(found, key=lambda x: (-(x.end-x.start), x.start, x.surface)):
            if not any(item.start < old.end and old.start < item.end for old in selected):
                selected.append(item)
        return sorted(selected, key=lambda x: (x.start, x.end, x.surface))

    def _extract_one(self, oid: str, text: str) -> list[ConstructionObservation]:
        mentions = self._mentions(text, self._arguments)
        output = []
        for predicate in self._predicates:
            start = 0
            while True:
                pos = text.find(predicate, start)
                if pos < 0:
                    break
                end = pos + len(predicate)
                # The experiment is intentionally limited to exactly two explicit
                # candidate arguments; ambiguity is rejected rather than guessed.
                relevant = [m for m in mentions if m.end <= pos or m.start >= end]
                if len(relevant) == 2 and relevant[0].end <= relevant[1].start:
                    first, second = relevant
                    first_side = "L" if first.end <= pos else "R"
                    second_side = "L" if second.end <= pos else "R"
                    gap = text[first.end:second.start]
                    # Preserve the observed construction cue, not a hand-written
                    # 把/被 label. Exact signatures intentionally limit generality.
                    signature = f"{first_side}{second_side}|{gap}"
                    output.append(ConstructionObservation(
                        oid, text, predicate, pos, end, (first, second), signature
                    ))
                start = pos + 1
        return output

    def fit(self, observations: Mapping[str, str], *,
            predicates: Sequence[str], arguments: Sequence[str]) -> dict:
        if not isinstance(observations, Mapping) or not observations:
            raise ValueError("observations must be a non-empty ID-to-text mapping")
        for oid, text in observations.items():
            if not isinstance(oid, str) or not oid.strip() or not isinstance(text, str) or not text:
                raise ValueError("observation IDs and raw text must be non-empty")
        self._predicates = self._validate(predicates, "predicates")
        self._arguments = self._validate(arguments, "arguments")
        extracted = []
        for oid, text in sorted(observations.items()):
            extracted.extend(self._extract_one(oid, text))

        # Canonical order is not a semantic-role annotation: it is the observed
        # order in a frame whose predicate lies between the two arguments.
        canonical_by_pair = {}
        for item in extracted:
            a, b = item.observed_arguments
            if item.signature.startswith("LR|"):
                canonical_by_pair[(item.predicate, frozenset((a.surface, b.surface)))] = (
                    a.surface, b.surface
                )

        votes: dict[tuple[str, str], list[bool]] = {}
        for item in extracted:
            a, b = item.observed_arguments
            pair = (item.predicate, frozenset((a.surface, b.surface)))
            canonical = canonical_by_pair.get(pair)
            if canonical is None:
                continue
            same = (a.surface, b.surface) == canonical
            votes.setdefault((item.predicate, item.signature), []).append(same)

        learned = {}
        for key, values in sorted(votes.items()):
            same_count = sum(values)
            reverse_count = len(values) - same_count
            if len(values) >= self.min_alignment_pairs and same_count != reverse_count:
                learned[key] = {
                    "orientation": "same" if same_count > reverse_count else "reversed",
                    "alignment_pair_count": len(values),
                    "same_order_votes": same_count,
                    "reversed_order_votes": reverse_count,
                }
        self._pattern_orientation = learned
        self._training_observations = tuple(extracted)
        self._fitted = True
        return {
            "input_observation_count": len(observations),
            "extracted_frame_count": len(extracted),
            "canonical_pair_count": len(canonical_by_pair),
            "learned_construction_count": len(learned),
            "learned_constructions": [
                {"predicate": p, "signature": sig, **value}
                for (p, sig), value in sorted(learned.items())
            ],
            "role_labels_used": False,
            "alignment_supervision": "repeated_entity_pair_identity",
        }

    def analyze(self, observation_id: str, raw_text: str, *,
                additional_arguments: Sequence[str] = ()) -> dict:
        if not self._fitted:
            raise ValueError("fit must be called before analyze")
        if not isinstance(observation_id, str) or not observation_id.strip():
            raise ValueError("observation_id must be non-empty")
        if not isinstance(raw_text, str) or not raw_text:
            raise ValueError("raw_text must be non-empty")
        extra = self._validate(additional_arguments, "additional_arguments") if additional_arguments else ()
        old = self._arguments
        self._arguments = tuple(dict.fromkeys(old + extra))
        try:
            extracted = self._extract_one(observation_id, raw_text)
        finally:
            self._arguments = old
        frames = []
        for item in extracted:
            a, b = item.observed_arguments
            learned = self._pattern_orientation.get((item.predicate, item.signature))
            if learned is None:
                canonical = None
                status = "UNKNOWN_CONSTRUCTION"
            else:
                canonical = (a.surface, b.surface) if learned["orientation"] == "same" else (b.surface, a.surface)
                status = "ALIGNED"
            frames.append({
                "observation": item.to_dict(),
                "canonical_argument_order": list(canonical) if canonical else None,
                "alignment_status": status,
                "alignment_evidence": learned,
            })
        return {
            "observation_id": observation_id,
            "raw_text": raw_text,
            "frames": frames,
            "diagnostics": {
                "frame_count": len(frames),
                "aligned_frame_count": sum(x["alignment_status"] == "ALIGNED" for x in frames),
                "semantic_roles": "NOT_ASSIGNED",
            },
        }

    def training_traces(self) -> list[dict]:
        if not self._fitted:
            raise ValueError("fit must be called before training_traces")
        return [x.to_dict() for x in self._training_observations]
