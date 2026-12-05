"""SEGMENTATION-04 controlled validation fixture.

Public learner input contains raw text and registered candidate occurrences only.
Expected segmentations and inventory-completeness labels stay in evaluator records.
This is a validation fixture, not a language learner or a final-heldout release.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
from typing import Sequence


@dataclass(frozen=True)
class PublicCandidate:
    candidate_id: str
    start: int
    end: int
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class PublicCase:
    case_id: str
    context_id: str
    text: str
    candidates: tuple[PublicCandidate, ...]


@dataclass(frozen=True)
class _HiddenCase:
    case_id: str
    accepted_alternatives: tuple[tuple[tuple[int, int], ...], ...]
    inventory_complete: bool
    scenario: str


@dataclass(frozen=True)
class Segmentation04Fixture:
    public_cases: tuple[PublicCase, ...]
    _hidden_cases: tuple[_HiddenCase, ...]


def _opaque(seed: int, name: str) -> str:
    return "s04-" + hashlib.sha256(f"{seed}|{name}|nca".encode()).hexdigest()[:20]


def _case(seed: int, name: str, context: str, text: str,
          spans: Sequence[tuple[int, int]], accepted, complete: bool,
          scenario: str) -> tuple[PublicCase, _HiddenCase]:
    case_id = _opaque(seed, name)
    candidates = tuple(
        PublicCandidate(
            candidate_id=_opaque(seed, f"{name}-candidate-{i}"),
            start=a, end=b,
            evidence_ids=(f"ev-{_opaque(seed, f'{name}-{i}')[4:16]}",),
        )
        for i, (a, b) in enumerate(spans)
    )
    return (
        PublicCase(case_id, _opaque(seed, f"context-{context}"), text, candidates),
        _HiddenCase(case_id, tuple(tuple(tuple(span) for span in alt) for alt in accepted),
                    complete, scenario),
    )


def generate_segmentation04_validation_fixture(seed: int = 20261205) -> Segmentation04Fixture:
    """Generate fixed validation scenarios; no final-heldout partition exists here."""
    rows = [
        # Two competing, fully grounded segmentations; both accepted to retain ambiguity.
        _case(seed, "ambiguous-two-valid", "c1", "甲乙丙丁",
              [(0, 4), (0, 2), (2, 4)],
              [[(0, 4)], [(0, 2), (2, 4)]], True, "MULTIPLE_VALID_SEGMENTATIONS"),
        # The same surface is one unit in this context.
        _case(seed, "same-surface-whole", "c2", "山海风铃",
              [(0, 3), (3, 4), (0, 2), (2, 4)],
              [[(0, 3), (3, 4)]], True, "CONTEXT_DEPENDENT_SURFACE"),
        # The same substring crosses the gold boundary in this context.
        _case(seed, "same-surface-split", "c3", "山海风铃",
              [(0, 3), (3, 4), (0, 2), (2, 4)],
              [[(0, 2), (2, 4)]], True, "CONTEXT_DEPENDENT_SURFACE"),
        # The registered candidates leave [2,3) uncovered. No valid tiling exists.
        _case(seed, "incomplete-inventory-gap", "c4", "甲乙丙丁戊",
              [(0, 2), (3, 5), (0, 5)],
              [], False, "INCOMPLETE_CANDIDATE_INVENTORY"),
        # Candidate inventory supports a unique full segmentation.
        _case(seed, "unique-complete", "c5", "春夏秋冬",
              [(0, 2), (2, 4)],
              [[(0, 2), (2, 4)]], True, "UNIQUE_VALID_SEGMENTATION"),
    ]
    public = tuple(x[0] for x in rows)
    hidden = tuple(x[1] for x in rows)
    if len({x.case_id for x in public}) != len(public):
        raise ValueError("duplicate case IDs")
    for case in public:
        if not case.text or not case.candidates:
            raise ValueError("public case requires text and candidate occurrences")
        seen = set()
        for candidate in case.candidates:
            key = (candidate.candidate_id, candidate.start, candidate.end)
            if key in seen or not candidate.candidate_id:
                raise ValueError("duplicate or invalid candidate occurrence")
            seen.add(key)
            if type(candidate.start) is not int or type(candidate.end) is not int:
                raise ValueError("candidate boundaries must be integers")
            if candidate.start < 0 or candidate.end <= candidate.start or candidate.end > len(case.text):
                raise ValueError("candidate span outside raw text")
            if case.text[candidate.start:candidate.end] == "":
                raise ValueError("empty candidate surface")
            if not candidate.evidence_ids or len(set(candidate.evidence_ids)) != len(candidate.evidence_ids):
                raise ValueError("each candidate requires unique evidence IDs")
    return Segmentation04Fixture(public, hidden)


class HiddenSegmentation04Evaluator:
    """Aggregate-only evaluator. It never returns per-case gold or predictions."""
    def __init__(self, hidden_cases: Sequence[_HiddenCase]):
        if not hidden_cases or len({x.case_id for x in hidden_cases}) != len(hidden_cases):
            raise ValueError("hidden cases must be non-empty with unique IDs")
        self.__hidden = {x.case_id: x for x in hidden_cases}

    def evaluate(self, predictions: Sequence[dict]) -> dict:
        if not isinstance(predictions, (list, tuple)):
            raise ValueError("predictions must be a sequence")
        if len(predictions) != len(self.__hidden):
            raise ValueError("one prediction per validation case is required")
        by_id = {}
        for row in predictions:
            if not isinstance(row, dict) or set(row) != {"case_id", "selected_spans"}:
                raise ValueError("invalid prediction schema")
            case_id = row["case_id"]
            if case_id not in self.__hidden or case_id in by_id:
                raise ValueError("unknown or duplicate case_id")
            spans = row["selected_spans"]
            if spans is not None:
                if not isinstance(spans, (list, tuple)) or not spans:
                    raise ValueError("selected_spans must be non-empty or null")
                normalized = tuple(tuple(x) for x in spans)
                if any(len(x) != 2 or any(type(v) is not int for v in x) for x in normalized):
                    raise ValueError("invalid selected span")
                if any(a < 0 or b <= a for a, b in normalized):
                    raise ValueError("invalid selected boundaries")
            else:
                normalized = None
            by_id[case_id] = normalized
        correct = covered = false_certainty = abstained_complete = 0
        complete_count = incomplete_count = 0
        for case_id, hidden in self.__hidden.items():
            selected = by_id[case_id]
            if hidden.inventory_complete:
                complete_count += 1
                if selected is not None:
                    covered += 1
                    if selected in hidden.accepted_alternatives:
                        correct += 1
                    else:
                        false_certainty += 1
                else:
                    abstained_complete += 1
            else:
                incomplete_count += 1
                if selected is not None:
                    false_certainty += 1
                else:
                    correct += 1
        total = len(self.__hidden)
        return {
            "split": "validation",
            "case_count": total,
            "complete_inventory_cases": complete_count,
            "incomplete_inventory_cases": incomplete_count,
            "correct_decisions": correct,
            "accuracy_all_cases": correct / total,
            "coverage_complete_inventory": (
                (complete_count - abstained_complete) / complete_count if complete_count else 0.0
            ),
            "false_certainty_cases": false_certainty,
            "abstained_on_complete_cases": abstained_complete,
            "correct_abstentions_on_incomplete_cases": incomplete_count - false_certainty,
            "gold_labels_disclosed": 0,
            "per_case_results_disclosed": False,
        }


def public_payload(fixture: Segmentation04Fixture) -> dict:
    return {
        "schema_version": 1,
        "cases": [{
            "case_id": case.case_id,
            "context_id": case.context_id,
            "text": case.text,
            "candidates": [{
                "candidate_id": row.candidate_id,
                "start": row.start,
                "end": row.end,
                "surface": case.text[row.start:row.end],
                "evidence_ids": list(row.evidence_ids),
            } for row in case.candidates],
        } for case in fixture.public_cases],
    }
