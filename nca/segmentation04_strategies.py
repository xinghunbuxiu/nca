"""Public-input-only S0/S1/S2 decision strategies for SEGMENTATION-04.

The strategies never inspect evaluator labels. They consume public candidate
occurrences and explicitly supplied inquiry responses. The response source is
external; these functions do not synthesize teacher answers.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence


@dataclass(frozen=True)
class PublicSpan:
    candidate_id: str
    start: int
    end: int
    evidence_ids: tuple[str, ...]


def _validate_case(case: dict) -> tuple[str, list[PublicSpan]]:
    if not isinstance(case, dict) or set(case) != {
        "case_id", "context_id", "text", "candidates"
    }:
        raise ValueError("invalid public case")
    text = case["text"]
    if not isinstance(text, str) or not text:
        raise ValueError("case text must be non-empty")
    spans = []
    seen = set()
    for row in case["candidates"]:
        if set(row) != {"candidate_id", "start", "end", "surface", "evidence_ids"}:
            raise ValueError("invalid public candidate schema")
        key = (row["candidate_id"], row["start"], row["end"])
        if (not isinstance(row["candidate_id"], str) or not row["candidate_id"]
                or key in seen or type(row["start"]) is not int
                or type(row["end"]) is not int or row["start"] < 0
                or row["end"] <= row["start"] or row["end"] > len(text)
                or text[row["start"]:row["end"]] != row["surface"]
                or not row["evidence_ids"]):
            raise ValueError("invalid candidate occurrence")
        seen.add(key)
        spans.append(PublicSpan(row["candidate_id"], row["start"], row["end"],
                                tuple(row["evidence_ids"])))
    return text, spans


def enumerate_grounded_tilings(text: str, spans: Sequence[PublicSpan],
                                max_tilings: int = 128) -> tuple[tuple[PublicSpan, ...], ...]:
    """Enumerate complete, gap-free tilings grounded in registered spans."""
    if type(max_tilings) is not int or max_tilings < 1:
        raise ValueError("max_tilings must be positive")
    by_start: dict[int, list[PublicSpan]] = {}
    for span in spans:
        if span.start < 0 or span.end <= span.start or span.end > len(text):
            raise ValueError("span outside text")
        by_start.setdefault(span.start, []).append(span)
    for rows in by_start.values():
        rows.sort(key=lambda x: (x.end, x.candidate_id))
    results: list[tuple[PublicSpan, ...]] = []

    def visit(position: int, chosen: tuple[PublicSpan, ...]) -> None:
        if len(results) >= max_tilings:
            return
        if position == len(text):
            results.append(chosen)
            return
        for span in by_start.get(position, []):
            visit(span.end, chosen + (span,))

    visit(0, ())
    return tuple(results)


def s0_no_inquiry(public_payload: dict) -> list[dict]:
    """S0 abstains for every case; no hidden-label access."""
    return [{"case_id": row["case_id"], "selected_spans": None}
            for row in public_payload["cases"]]


def s1_binary_inquiry(public_payload: dict,
                      responses: Mapping[str, str]) -> tuple[list[dict], list[dict]]:
    """S1 accepts exact-occurrence YES/NO/UNSURE responses.

    A unique fully-YES tiling is selected. Multiple valid tilings remain
    ambiguous and therefore abstain. Missing/UNSURE responses are not NO.
    """
    predictions, inquiries = [], []
    for case in public_payload["cases"]:
        text, spans = _validate_case(case)
        yes = []
        for span in spans:
            answer = responses.get(span.candidate_id)
            if answer not in {"YES", "NO", "UNSURE"}:
                inquiries.append({"case_id": case["case_id"],
                                  "candidate_id": span.candidate_id,
                                  "question": "IS_THIS_EXACT_OCCURRENCE_A_UNIT"})
            if answer == "YES":
                yes.append(span)
        tilings = enumerate_grounded_tilings(text, yes)
        chosen = tilings[0] if len(tilings) == 1 else None
        predictions.append({
            "case_id": case["case_id"],
            "selected_spans": ([[x.start, x.end] for x in chosen]
                               if chosen is not None else None),
        })
    return predictions, inquiries


def _alternative_id(tiling: Sequence[PublicSpan]) -> str:
    return "alt:" + "|".join(
        f"{x.candidate_id}@{x.start}:{x.end}" for x in tiling
    )


def s2_contrastive_inquiry(public_payload: dict,
                           responses: Mapping[str, str]) -> tuple[list[dict], list[dict]]:
    """S2 chooses among all registered, evidence-grounded complete tilings.

    Responses map case_id to an offered alternative ID, NONE_OF_THE_ABOVE,
    or UNSURE. If there is no complete tiling, no contrastive question is
    issued. Multiple alternatives are preserved unless explicitly resolved.
    """
    predictions, inquiries = [], []
    for case in public_payload["cases"]:
        text, spans = _validate_case(case)
        tilings = enumerate_grounded_tilings(text, spans)
        alternatives = [(_alternative_id(row), row) for row in tilings]
        if not alternatives:
            predictions.append({"case_id": case["case_id"], "selected_spans": None})
            continue
        answer = responses.get(case["case_id"])
        if answer is None:
            inquiries.append({
                "case_id": case["case_id"],
                "question": "SELECT_A_GROUNDED_COMPLETE_SEGMENTATION",
                "options": [x[0] for x in alternatives] + ["NONE_OF_THE_ABOVE", "UNSURE"],
                "answer_capacity_bits": __import__("math").log2(len(alternatives) + 2),
            })
            selected = None
        elif answer in {"NONE_OF_THE_ABOVE", "UNSURE"}:
            selected = None
        else:
            match = next((row for alt_id, row in alternatives if alt_id == answer), None)
            if match is None:
                raise ValueError("S2 response must select a listed alternative or special option")
            selected = match
        predictions.append({
            "case_id": case["case_id"],
            "selected_spans": ([[x.start, x.end] for x in selected]
                               if selected is not None else None),
        })
    return predictions, inquiries
