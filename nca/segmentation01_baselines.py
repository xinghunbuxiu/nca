"""Simple, deliberately non-learning baselines for SEGMENTATION-01 v2."""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import Iterable

from nca.segmentation01_fixture_v2 import Segmentation01Fixture


def _training_substring_statistics(
    fixture: Segmentation01Fixture, min_length: int = 1, max_length: int = 5,
) -> tuple[Counter[str], dict[str, set[str]]]:
    """Count every raw substring, including context fragments and cross-boundary noise."""
    counts: Counter[str] = Counter()
    observers: dict[str, set[str]] = defaultdict(set)
    for row in fixture.training.observations:
        text = row.text
        for start in range(len(text)):
            for end in range(start + min_length, min(len(text), start + max_length) + 1):
                piece = text[start:end]
                counts[piece] += 1
                observers[piece].add(row.observation_id)
    return counts, observers


def empty_baseline(fixture: Segmentation01Fixture) -> dict[str, list[tuple[int, int]]]:
    return {row.observation_id: [] for row in fixture.heldout.observations}


def frequency_baseline(
    fixture: Segmentation01Fixture, *, min_total_occurrences: int = 4,
    min_distinct_observations: int = 2, max_length: int = 5,
) -> dict[str, list[tuple[int, int]]]:
    """Predict every occurrence of any sufficiently frequent training substring."""
    counts, observers = _training_substring_statistics(fixture, 1, max_length)
    candidates = {
        piece for piece, count in counts.items()
        if count >= min_total_occurrences
        and len(observers[piece]) >= min_distinct_observations
    }
    return {
        row.observation_id: sorted({
            (start, start + len(piece))
            for piece in candidates
            for start in _all_occurrences(row.text, piece)
        })
        for row in fixture.heldout.observations
    }


def fixed_length_baseline(
    fixture: Segmentation01Fixture, *, length: int = 2,
) -> dict[str, list[tuple[int, int]]]:
    if type(length) is not int or length <= 0:
        raise ValueError("length must be a positive integer")
    return {
        row.observation_id: [
            (start, start + length)
            for start in range(0, len(row.text) - length + 1)
        ]
        for row in fixture.heldout.observations
    }


def longest_match_baseline(
    fixture: Segmentation01Fixture, *, min_distinct_observations: int = 2,
    min_total_occurrences: int = 3, max_length: int = 5,
) -> dict[str, list[tuple[int, int]]]:
    """Greedy longest match over repeated raw substrings; no gold or tokenizer."""
    counts, observers = _training_substring_statistics(fixture, 1, max_length)
    candidates = [
        piece for piece, count in counts.items()
        if count >= min_total_occurrences
        and len(observers[piece]) >= min_distinct_observations
    ]
    candidates.sort(key=lambda piece: (-len(piece), piece))
    output = {}
    for row in fixture.heldout.observations:
        spans = []
        cursor = 0
        while cursor < len(row.text):
            match = next(
                (piece for piece in candidates if row.text.startswith(piece, cursor)),
                None,
            )
            if match is None:
                cursor += 1
            else:
                spans.append((cursor, cursor + len(match)))
                cursor += len(match)
        output[row.observation_id] = spans
    return output


def _all_occurrences(text: str, piece: str) -> Iterable[int]:
    start = 0
    while True:
        found = text.find(piece, start)
        if found < 0:
            return
        yield found
        start = found + 1
