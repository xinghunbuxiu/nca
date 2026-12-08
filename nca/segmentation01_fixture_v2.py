"""SEGMENTATION-01 fixture v2: variable-length hidden units and aggregate-only evaluator.

This module is deliberately separate from the frozen LEXICON-02 v1 fixture.
The learner receives raw text and opaque IDs only. Gold records stay inside
HiddenSegmentationEvaluator and are transferred only to the trusted evaluator
worker by a later harness implementation.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import random
import re
from typing import Mapping, Sequence


@dataclass(frozen=True)
class PublicObservation:
    observation_id: str
    text: str

    def to_dict(self) -> dict[str, str]:
        return {"observation_id": self.observation_id, "text": self.text}


@dataclass(frozen=True)
class PublicDataset:
    schema_version: int
    observations: tuple[PublicObservation, ...]

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "observations": [item.to_dict() for item in self.observations],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"))


@dataclass(frozen=True)
class _Gold:
    observation_id: str
    target_spans: tuple[tuple[int, int], ...]
    family_id: str
    split: str
    known_expression_case: bool
    text_length: int


class HiddenSegmentationEvaluator:
    """Keeps target spans private and returns aggregate metrics only."""

    def __init__(self, records: Sequence[_Gold]) -> None:
        if not records:
            raise ValueError("evaluator requires gold records")
        ids = [row.observation_id for row in records]
        if len(ids) != len(set(ids)):
            raise ValueError("gold observation IDs must be unique")
        if any(row.split not in {"train", "heldout"} for row in records):
            raise ValueError("invalid split")
        self.__records = tuple(records)

    def evaluate(self, predictions: Mapping[str, Sequence[tuple[int, int]]]) -> dict:
        heldout = [row for row in self.__records if row.split == "heldout"]
        allowed = {row.observation_id for row in heldout}
        if set(predictions) - allowed:
            raise ValueError("predictions contain unknown or non-heldout IDs")

        gold_spans = {
            (row.observation_id, span)
            for row in heldout for span in row.target_spans
        }
        predicted_spans: set[tuple[str, tuple[int, int]]] = set()
        text_lengths = {row.observation_id: row.text_length for row in heldout}
        for oid, spans in predictions.items():
            if not isinstance(spans, (tuple, list)):
                raise ValueError("predicted spans must be a sequence")
            for span in spans:
                if (not isinstance(span, (tuple, list)) or len(span) != 2
                        or type(span[0]) is not int or type(span[1]) is not int
                        or span[0] < 0 or span[1] <= span[0]
                        or span[1] > text_lengths[oid]):
                    raise ValueError("each predicted span must be a valid in-range integer pair")
                predicted_spans.add((oid, (span[0], span[1])))

        true_positive = len(gold_spans & predicted_spans)
        precision = true_positive / len(predicted_spans) if predicted_spans else 0.0
        recall = true_positive / len(gold_spans) if gold_spans else 0.0
        f1 = (2 * precision * recall / (precision + recall)
              if precision + recall else 0.0)

        gold_boundaries = {
            (oid, point)
            for oid, (start, end) in gold_spans
            for point in (start, end)
        }
        predicted_boundaries = {
            (oid, point)
            for oid, (start, end) in predicted_spans
            for point in (start, end)
        }
        boundary_tp = len(gold_boundaries & predicted_boundaries)
        boundary_precision = (boundary_tp / len(predicted_boundaries)
                              if predicted_boundaries else 0.0)
        boundary_recall = (boundary_tp / len(gold_boundaries)
                           if gold_boundaries else 0.0)
        boundary_f1 = (
            2 * boundary_precision * boundary_recall /
            (boundary_precision + boundary_recall)
            if boundary_precision + boundary_recall else 0.0
        )

        unknown_ids = {
            row.observation_id for row in heldout
            if not row.known_expression_case
        }
        unknown_predictions = sum(
            len(set(tuple(span) for span in predictions.get(oid, ())))
            for oid in unknown_ids
        )
        return {
            "metric": "segmentation01_v2_exact_spans_and_boundaries",
            "heldout_case_count": len(heldout),
            "gold_span_count": len(gold_spans),
            "predicted_span_count": len(predicted_spans),
            "exact_span_true_positive": true_positive,
            "exact_span_false_positive": len(predicted_spans) - true_positive,
            "exact_span_precision": precision,
            "exact_span_recall": recall,
            "exact_span_f1": f1,
            "gold_boundary_count": len(gold_boundaries),
            "predicted_boundary_count": len(predicted_boundaries),
            "boundary_true_positive": boundary_tp,
            "boundary_false_positive": len(predicted_boundaries) - boundary_tp,
            "boundary_precision": boundary_precision,
            "boundary_recall": boundary_recall,
            "boundary_f1": boundary_f1,
            "unseen_expression_case_count": len(unknown_ids),
            "unseen_expression_false_positive_spans": unknown_predictions,
            "gold_labels_disclosed": 0,
        }


@dataclass(frozen=True)
class Segmentation01Fixture:
    training: PublicDataset
    heldout: PublicDataset
    evaluator: HiddenSegmentationEvaluator


# Lengths vary from one to five code points. Overlap is intentional.
_KNOWN_UNITS = (
    "山",          # 1
    "山海",        # 2; shared prefix
    "海风",        # 2; shared suffix/prefix
    "风铃",        # 2; shared prefix
    "山海风",      # 3; nested overlap
    "青石桥",      # 3
    "云杉林间",    # 4
    "远方星河岸",  # 5
)
_UNSEEN_UNITS = ("月下回声", "微光森林")
_TRAIN_LEFT = ("观察样本", "记录材料", "再次查看", "实验记录")
_TRAIN_RIGHT = ("值得复核", "暂存待查", "继续观察", "留下记录")
_HELDOUT_LEFT = ("另一轮样本", "新场景记录", "随后观察", "独立材料")
_HELDOUT_RIGHT = ("等待验证", "尚待确认", "继续比较", "保留疑问")


def _opaque_id(rng: random.Random) -> str:
    raw = rng.getrandbits(128).to_bytes(16, "big")
    return "seg-" + hashlib.sha256(raw).hexdigest()[:20]


def _span(text: str, needle: str, start_at: int = 0) -> tuple[int, int]:
    start = text.index(needle, start_at)
    return start, start + len(needle)


def generate_segmentation01_fixture(seed: int = 20261205) -> Segmentation01Fixture:
    """Create group-isolated raw materials; no gold metadata enters public data."""
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    rng = random.Random(seed)
    raw: list[tuple[str, tuple[tuple[int, int], ...], str, str, bool]] = []

    # Training: each known surface appears repeatedly with changing partners.
    for index, unit in enumerate(_KNOWN_UNITS):
        for repeat in range(3):
            partner = _KNOWN_UNITS[(index + repeat + 2) % len(_KNOWN_UNITS)]
            left = _TRAIN_LEFT[(index + repeat) % len(_TRAIN_LEFT)]
            right = _TRAIN_RIGHT[(index * 2 + repeat) % len(_TRAIN_RIGHT)]
            text = left + unit + partner + right
            first = _span(text, unit, len(left))
            second = _span(text, partner, first[1])
            raw.append((text, (first, second), f"train-family-{repeat}", "train", True))

    # Held-out: known units in new combinations and entirely different context families.
    for index, unit in enumerate(_KNOWN_UNITS):
        partner = _KNOWN_UNITS[(index * 3 + 1) % len(_KNOWN_UNITS)]
        left = _HELDOUT_LEFT[index % len(_HELDOUT_LEFT)]
        right = _HELDOUT_RIGHT[(index * 3) % len(_HELDOUT_RIGHT)]
        text = left + unit + partner + right
        first = _span(text, unit, len(left))
        second = _span(text, partner, first[1])
        raw.append((text, (first, second), f"heldout-family-{index % 4}", "heldout", True))

    # Completely unseen expression units are explicit UNKNOWN challenge cases.
    for index, unit in enumerate(_UNSEEN_UNITS):
        left = _HELDOUT_LEFT[(index + 1) % len(_HELDOUT_LEFT)]
        right = _HELDOUT_RIGHT[(index + 2) % len(_HELDOUT_RIGHT)]
        text = left + unit + right
        raw.append((text, (), f"heldout-unknown-family-{index}", "heldout", False))

    rng.shuffle(raw)
    training: list[PublicObservation] = []
    heldout: list[PublicObservation] = []
    gold: list[_Gold] = []
    for text, spans, family, split, known in raw:
        oid = _opaque_id(rng)
        observation = PublicObservation(oid, text)
        (training if split == "train" else heldout).append(observation)
        gold.append(_Gold(oid, spans, family, split, known, len(text)))

    rng.shuffle(training)
    rng.shuffle(heldout)
    return Segmentation01Fixture(
        PublicDataset(1, tuple(training)),
        PublicDataset(1, tuple(heldout)),
        HiddenSegmentationEvaluator(gold),
    )


def audit_segmentation01_fixture(fixture: Segmentation01Fixture) -> dict:
    """Audit public payload shape, opaque IDs, and train/held-out isolation."""
    train_ids = [row.observation_id for row in fixture.training.observations]
    heldout_ids = [row.observation_id for row in fixture.heldout.observations]
    if len(train_ids) != len(set(train_ids)) or len(heldout_ids) != len(set(heldout_ids)):
        raise ValueError("duplicate observation IDs")
    if set(train_ids) & set(heldout_ids):
        raise ValueError("train/held-out observation IDs overlap")
    families = fixture.evaluator._HiddenSegmentationEvaluator__records
    train_families = {row.family_id for row in families if row.split == "train"}
    heldout_families = {row.family_id for row in families if row.split == "heldout"}
    if train_families & heldout_families:
        raise ValueError("train/held-out context families overlap")

    for dataset in (fixture.training, fixture.heldout):
        payload = dataset.to_dict()
        if set(payload) != {"schema_version", "observations"} or payload["schema_version"] != 1:
            raise ValueError("invalid public payload schema")
        for row in payload["observations"]:
            if set(row) != {"observation_id", "text"}:
                raise ValueError("unexpected public metadata")
            if not re.fullmatch(r"seg-[0-9a-f]{20}", row["observation_id"]):
                raise ValueError("observation ID is not opaque-format")
            if not isinstance(row["text"], str) or not row["text"]:
                raise ValueError("observation text must be non-empty")

    return {
        "training_observations": len(train_ids),
        "heldout_observations": len(heldout_ids),
        "training_context_families": len(train_families),
        "heldout_context_families": len(heldout_families),
        "observation_id_overlap": 0,
        "context_family_overlap": 0,
        "public_fields_allowlisted": True,
        "variable_known_unit_lengths": sorted({len(unit) for unit in _KNOWN_UNITS}),
        "unseen_expression_units_hidden": True,
        "split_integrity": True,
    }
