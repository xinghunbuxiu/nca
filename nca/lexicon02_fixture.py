"""LEXICON-02 controlled fixture and evaluator boundary.

This research harness is not a security sandbox against hostile Python code.
Learner-facing payloads contain raw text and opaque IDs only. Gold spans,
concept labels, context-family metadata, and generation details are evaluator-only.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import json
import random
import re
from typing import Mapping, Sequence


@dataclass(frozen=True)
class Material:
    observation_id: str
    text: str

    def to_dict(self) -> dict[str, str]:
        return {"observation_id": self.observation_id, "text": self.text}


@dataclass(frozen=True)
class LearnerInput:
    schema_version: int
    observations: tuple[Material, ...]

    def to_dict(self) -> dict:
        return {"schema_version": self.schema_version,
                "observations": [item.to_dict() for item in self.observations]}

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"))


@dataclass(frozen=True)
class _GoldRecord:
    observation_id: str
    target_span: tuple[int, int]
    concept_id: str
    family_id: str
    split: str


class HiddenEvaluator:
    """Scores frozen predictions and returns aggregate metrics only."""

    def __init__(self, records: Sequence[_GoldRecord]) -> None:
        if not records:
            raise ValueError("evaluator requires gold records")
        ids = [item.observation_id for item in records]
        if len(ids) != len(set(ids)):
            raise ValueError("gold observation IDs must be unique")
        self.__records = tuple(records)

    def evaluate_segmentation(
        self, predictions: Mapping[str, Sequence[tuple[int, int]]]
    ) -> dict[str, int | float | str]:
        expected_ids = {x.observation_id for x in self.__records if x.split == "heldout"}
        if set(predictions) - expected_ids:
            raise ValueError("predictions contain unknown or non-heldout IDs")
        gold = {(x.observation_id, x.target_span)
                for x in self.__records if x.split == "heldout"}
        predicted: set[tuple[str, tuple[int, int]]] = set()
        for observation_id, spans in predictions.items():
            for span in spans:
                if (not isinstance(span, (tuple, list)) or len(span) != 2
                        or type(span[0]) is not int or type(span[1]) is not int
                        or span[0] < 0 or span[1] <= span[0]):
                    raise ValueError("each predicted span must be a valid integer pair")
                predicted.add((observation_id, (span[0], span[1])))
        tp = len(gold & predicted)
        precision = tp / len(predicted) if predicted else 0.0
        recall = tp / len(gold) if gold else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        return {"metric": "heldout_exact_target_span", "case_count": len(expected_ids),
                "predicted_case_count": len(predictions), "gold_span_count": len(gold),
                "predicted_span_count": len(predicted), "true_positive": tp,
                "precision": precision, "recall": recall, "f1": f1,
                "gold_labels_disclosed": 0}

    def evaluate_grounding_clusters(self, predictions: Mapping[str, str]) -> dict:
        """Pairwise clustering score; cluster names are arbitrary learner labels."""
        heldout = [x for x in self.__records if x.split == "heldout"]
        expected_ids = {x.observation_id for x in heldout}
        if set(predictions) - expected_ids:
            raise ValueError("predictions contain unknown or nonheldout IDs")
        rows = [x for x in heldout if x.observation_id in predictions]
        gold_pairs, predicted_pairs = set(), set()
        for i, left in enumerate(rows):
            for right in rows[i + 1:]:
                pair = (left.observation_id, right.observation_id)
                if left.concept_id == right.concept_id:
                    gold_pairs.add(pair)
                if predictions[left.observation_id] == predictions[right.observation_id]:
                    predicted_pairs.add(pair)
        tp = len(gold_pairs & predicted_pairs)
        precision = tp / len(predicted_pairs) if predicted_pairs else 0.0
        recall = tp / len(gold_pairs) if gold_pairs else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        return {"metric": "heldout_pairwise_concept_clustering", "case_count": len(rows),
                "evaluated_pair_count": len(rows) * (len(rows) - 1) // 2,
                "predicted_positive_pairs": len(predicted_pairs),
                "gold_positive_pairs": len(gold_pairs), "true_positive": tp,
                "precision": precision, "recall": recall, "f1": f1,
                "gold_labels_disclosed": 0}


@dataclass(frozen=True)
class GeneratedFixture:
    training_input: LearnerInput
    heldout_input: LearnerInput
    evaluator: HiddenEvaluator


_SURFACES = ("珂米", "露沙", "斐诺", "塔格")
_TRAIN_LEFT = ("今天记录", "请观察", "我发现", "实验中看到")
_TRAIN_RIGHT = ("的变化", "出现了", "需要检查", "保持记录")
_HELDOUT_LEFT = ("如果再次看到", "在另一轮实验里", "当样本出现", "随后我们观察")
_HELDOUT_RIGHT = ("就做标记", "请继续记录", "先不要判断", "再进行比较")


def _opaque_id(rng: random.Random) -> str:
    nonce = rng.getrandbits(128).to_bytes(16, "big")
    return "obs-" + hashlib.sha256(nonce).hexdigest()[:20]


def generate_fixture(seed: int = 20261204) -> GeneratedFixture:
    """Generate disjoint-context train/held-out materials with evaluator-only labels."""
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    rng = random.Random(seed)
    raw = []
    for concept_index, surface in enumerate(_SURFACES):
        concept_id = f"hidden-concept-{concept_index}"
        for index in range(4):
            left = _TRAIN_LEFT[(concept_index + index) % len(_TRAIN_LEFT)]
            right = _TRAIN_RIGHT[(concept_index * 2 + index) % len(_TRAIN_RIGHT)]
            start = len(left)
            raw.append((left + surface + right, (start, start + len(surface)),
                        concept_id, f"train-template-{index % 4}", "train"))
        for index in range(3):
            left = _HELDOUT_LEFT[(concept_index + index) % len(_HELDOUT_LEFT)]
            right = _HELDOUT_RIGHT[(concept_index * 2 + index) % len(_HELDOUT_RIGHT)]
            start = len(left)
            raw.append((left + surface + right, (start, start + len(surface)),
                        concept_id, f"heldout-template-{index % 4}", "heldout"))
    rng.shuffle(raw)
    training, heldout, gold = [], [], []
    for text, span, concept_id, family_id, split in raw:
        observation_id = _opaque_id(rng)
        material = Material(observation_id, text)
        (training if split == "train" else heldout).append(material)
        gold.append(_GoldRecord(observation_id, span, concept_id, family_id, split))
    rng.shuffle(training)
    rng.shuffle(heldout)
    return GeneratedFixture(LearnerInput(1, tuple(training)),
                            LearnerInput(1, tuple(heldout)), HiddenEvaluator(gold))


def audit_learner_payload(learner_input: LearnerInput, *,
                          forbidden_values: Sequence[str] = ()) -> dict:
    """Fail closed on unexpected fields, canary strings, or informative IDs."""
    payload = learner_input.to_dict()
    if set(payload) != {"schema_version", "observations"} or payload["schema_version"] != 1:
        raise ValueError("invalid learner payload schema")
    if not isinstance(payload["observations"], list):
        raise ValueError("observations must be a list")
    encoded, seen = learner_input.to_json(), set()
    for row in payload["observations"]:
        if set(row) != {"observation_id", "text"}:
            raise ValueError("unexpected observation metadata")
        oid, text = row["observation_id"], row["text"]
        if not isinstance(oid, str) or not re.fullmatch(r"obs-[0-9a-f]{20}", oid):
            raise ValueError("observation ID is not opaque-format")
        if oid in seen:
            raise ValueError("duplicate observation ID")
        seen.add(oid)
        if not isinstance(text, str) or not text:
            raise ValueError("observation text must be non-empty")
    if any(value and value in encoded for value in forbidden_values):
        raise ValueError("hidden canary value leaked into learner payload")
    return {"schema_valid": True, "observation_count": len(seen),
            "opaque_id_count": len(seen), "forbidden_canary_hits": 0,
            "hidden_fields_exposed": False}


def audit_split_integrity(fixture: GeneratedFixture) -> dict:
    train = {x.observation_id for x in fixture.training_input.observations}
    heldout = {x.observation_id for x in fixture.heldout_input.observations}
    if train & heldout:
        raise ValueError("train/held-out observation IDs overlap")
    if len(train) != len(fixture.training_input.observations):
        raise ValueError("duplicate training IDs")
    if len(heldout) != len(fixture.heldout_input.observations):
        raise ValueError("duplicate held-out IDs")
    records = fixture.evaluator._HiddenEvaluator__records
    train_families = {x.family_id for x in records if x.split == "train"}
    heldout_families = {x.family_id for x in records if x.split == "heldout"}
    if train_families & heldout_families:
        raise ValueError("train/held-out context families overlap")
    return {"train_observations": len(train), "heldout_observations": len(heldout),
            "train_context_families": len(train_families),
            "heldout_context_families": len(heldout_families),
            "observation_id_overlap": 0, "context_family_overlap": 0,
            "split_integrity": True}
