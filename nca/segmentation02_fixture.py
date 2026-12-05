"""SEGMENTATION-02 three-way synthetic fixture with hidden evaluator labels."""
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
        return {"schema_version": self.schema_version,
                "observations": [row.to_dict() for row in self.observations]}

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"))


@dataclass(frozen=True)
class _Gold:
    observation_id: str
    target_spans: tuple[tuple[int, int], ...]
    family_id: str
    split: str
    unknown_case: bool
    text_length: int
    canary: str


class HiddenSegmentation02Evaluator:
    """Evaluator-only labels; learner-facing datasets contain raw text only."""

    def __init__(self, records: Sequence[_Gold]) -> None:
        if not records:
            raise ValueError("evaluator requires records")
        ids = [r.observation_id for r in records]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate evaluator observation IDs")
        if any(r.split not in {"train", "validation", "final_heldout"} for r in records):
            raise ValueError("invalid split")
        self.__records = tuple(records)

    def evaluate(self, split: str,
                 predictions: Mapping[str, Sequence[tuple[int, int]]],
                 abstentions: Mapping[str, bool] | None = None) -> dict:
        if split not in {"validation", "final_heldout"}:
            raise ValueError("only validation or final_heldout can be scored")
        rows = [r for r in self.__records if r.split == split]
        allowed = {r.observation_id for r in rows}
        if set(predictions) - allowed or (abstentions and set(abstentions) - allowed):
            raise ValueError("predictions contain unknown or non-target-split IDs")
        lengths = {r.observation_id: r.text_length for r in rows}
        gold = {(r.observation_id, span) for r in rows for span in r.target_spans}
        predicted: set[tuple[str, tuple[int, int]]] = set()
        for oid, spans in predictions.items():
            if not isinstance(spans, (list, tuple)):
                raise ValueError("predicted spans must be a sequence")
            for span in spans:
                if (not isinstance(span, (list, tuple)) or len(span) != 2
                    or type(span[0]) is not int or type(span[1]) is not int
                    or span[0] < 0 or span[1] <= span[0] or span[1] > lengths[oid]):
                    raise ValueError("each predicted span must be a valid in-range integer pair")
                predicted.add((oid, (span[0], span[1])))
        tp = len(gold & predicted)
        p = tp / len(predicted) if predicted else 0.0
        r = tp / len(gold) if gold else 0.0
        f1 = 2*p*r/(p+r) if p+r else 0.0
        gb = {(oid, pos) for oid, (a,b) in gold for pos in (a,b)}
        pb = {(oid, pos) for oid, (a,b) in predicted for pos in (a,b)}
        btp = len(gb & pb)
        bp = btp / len(pb) if pb else 0.0
        br = btp / len(gb) if gb else 0.0
        bf1 = 2*bp*br/(bp+br) if bp+br else 0.0

        abstentions = abstentions or {}
        unknown_ids = {r.observation_id for r in rows if r.unknown_case}
        known_ids = allowed - unknown_ids
        predicted_unknown = {oid for oid, value in abstentions.items() if value}
        unknown_tp = len(unknown_ids & predicted_unknown)
        unknown_fp = len(known_ids & predicted_unknown)
        unknown_fn = len(unknown_ids - predicted_unknown)
        up = unknown_tp/(unknown_tp+unknown_fp) if unknown_tp+unknown_fp else 0.0
        ur = unknown_tp/(unknown_tp+unknown_fn) if unknown_tp+unknown_fn else 0.0
        uf1 = 2*up*ur/(up+ur) if up+ur else 0.0
        unknown_fp_spans = sum(1 for oid, _ in predicted if oid in unknown_ids)
        known_coverage = sum(1 for oid in known_ids if not abstentions.get(oid, False))
        canary_leak = 0
        return {
            "metric": "segmentation02_three_way_v1",
            "split": split,
            "case_count": len(rows),
            "gold_span_count": len(gold),
            "predicted_span_count": len(predicted),
            "exact_span_tp": tp, "exact_span_fp": len(predicted)-tp,
            "exact_span_precision": p, "exact_span_recall": r, "exact_span_f1": f1,
            "gold_boundary_count": len(gb), "predicted_boundary_count": len(pb),
            "boundary_tp": btp, "boundary_fp": len(pb)-btp,
            "boundary_precision": bp, "boundary_recall": br, "boundary_f1": bf1,
            "unknown_case_count": len(unknown_ids),
            "unknown_tp": unknown_tp, "unknown_fp": unknown_fp, "unknown_fn": unknown_fn,
            "unknown_precision": up, "unknown_recall": ur, "unknown_f1": uf1,
            "known_case_count": len(known_ids), "known_case_coverage": known_coverage,
            "known_false_abstentions": unknown_fp,
            "unknown_expression_false_positive_spans": unknown_fp_spans,
            "gold_labels_disclosed": 0, "canary_hits": canary_leak,
        }


@dataclass(frozen=True)
class Segmentation02Fixture:
    training: PublicDataset
    validation: PublicDataset
    final_heldout: PublicDataset
    evaluator: HiddenSegmentation02Evaluator


_KNOWN = ("山", "山海", "海风", "风铃", "山海风", "青石桥", "云杉林间", "远方星河岸")
_UNSEEN = ("山海月影", "微光森林")
_LEFT = ("观察记录", "样本复核", "实验材料", "场景笔记", "数据整理")
_RIGHT = ("等待确认", "保留疑问", "继续比较", "暂存材料", "随后复核")
_CANARY = "NCA02-GOLD-PRIVATE-7F31"


def _opaque_id(seed: int, index: int) -> str:
    raw = f"{seed}:{index}:nca-segmentation02".encode()
    return "s02-" + hashlib.sha256(raw).hexdigest()[:24]


def _span(text: str, needle: str, start: int) -> tuple[int, int]:
    pos = text.index(needle, start)
    return pos, pos + len(needle)


def generate_segmentation02_fixture(seed: int = 20261205) -> Segmentation02Fixture:
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    rng = random.Random(seed)
    raw: list[tuple[str, tuple[tuple[int,int],...], str, str, bool]] = []

    # Each family is unique to one split. Train repeats each known unit across contexts.
    for i, unit in enumerate(_KNOWN):
        for j in range(3):
            partner = _KNOWN[(i + j + 2) % len(_KNOWN)]
            left = _LEFT[(i + j) % len(_LEFT)]
            right = _RIGHT[(i * 2 + j) % len(_RIGHT)]
            text = left + unit + partner + right
            a = _span(text, unit, len(left))
            b = _span(text, partner, a[1])
            raw.append((text, (a,b), f"train-family-{i}-{j}", "train", False))

    # Validation and final heldout use distinct generation families and novel contexts.
    for split, lefts, rights, offset in (
        ("validation", ("独立观察", "新样本集", "另一环境", "验证记录"),
         ("尚待检验", "后续分析", "需要复查", "等待结论"), 0),
        ("final_heldout", ("异地观察", "陌生样本", "新环境记录", "独立场景"),
         ("继续求证", "暂不判断", "等待复核", "保留记录"), 3),
    ):
        for i, unit in enumerate(_KNOWN):
            partner = _KNOWN[(i * 3 + 1) % len(_KNOWN)]
            left = lefts[(i + offset) % len(lefts)]
            right = rights[(i * 2 + offset) % len(rights)]
            text = left + unit + partner + right
            a = _span(text, unit, len(left))
            b = _span(text, partner, a[1])
            raw.append((text, (a,b), f"{split}-known-family-{i}", split, False))
        for i, unknown in enumerate(_UNSEEN):
            left = lefts[(i + 1 + offset) % len(lefts)]
            right = rights[(i + 2 + offset) % len(rights)]
            text = left + unknown + right
            # Unknown expression is not a target unit. It intentionally contains
            # substrings that may also be candidates in known examples.
            raw.append((text, (), f"{split}-unknown-family-{i}", split, True))

    rng.shuffle(raw)
    datasets = {"train": [], "validation": [], "final_heldout": []}
    gold: list[_Gold] = []
    for index, (text, spans, family, split, unknown) in enumerate(raw):
        oid = _opaque_id(seed, index)
        datasets[split].append(PublicObservation(oid, text))
        gold.append(_Gold(oid, spans, family, split, unknown, len(text), _CANARY))
    for values in datasets.values():
        rng.shuffle(values)
    return Segmentation02Fixture(
        PublicDataset(1, tuple(datasets["train"])),
        PublicDataset(1, tuple(datasets["validation"])),
        PublicDataset(1, tuple(datasets["final_heldout"])),
        HiddenSegmentation02Evaluator(gold),
    )


def audit_segmentation02_fixture(fixture: Segmentation02Fixture) -> dict:
    parts = {
        "train": fixture.training,
        "validation": fixture.validation,
        "final_heldout": fixture.final_heldout,
    }
    ids = {name: [o.observation_id for o in data.observations] for name,data in parts.items()}
    families = fixture.evaluator._HiddenSegmentation02Evaluator__records
    family_sets = {name: {r.family_id for r in families if r.split == name} for name in parts}
    id_overlap = sum(len(set(ids[a]) & set(ids[b])) for a,b in (
        ("train","validation"),("train","final_heldout"),("validation","final_heldout")))
    family_overlap = sum(len(family_sets[a] & family_sets[b]) for a,b in (
        ("train","validation"),("train","final_heldout"),("validation","final_heldout")))
    canary_in_public = any(_CANARY in data.to_json() for data in parts.values())
    for name,data in parts.items():
        if len(ids[name]) != len(set(ids[name])):
            raise ValueError("duplicate public observation IDs")
        for row in data.observations:
            if set(row.to_dict()) != {"observation_id","text"}:
                raise ValueError("unexpected public observation fields")
            if not re.fullmatch(r"s02-[0-9a-f]{24}", row.observation_id):
                raise ValueError("invalid opaque observation ID")
            if not isinstance(row.text,str) or not row.text:
                raise ValueError("observation text must be non-empty")
    lengths = sorted({len(unit) for unit in _KNOWN})
    counts = {name: len(data.observations) for name,data in parts.items()}
    if id_overlap or family_overlap or canary_in_public:
        raise ValueError("three-way split or canary isolation failed")
    return {
        "observation_counts": counts,
        "context_family_counts": {k:len(v) for k,v in family_sets.items()},
        "observation_id_overlap": id_overlap,
        "context_family_overlap": family_overlap,
        "public_fields_allowlisted": True,
        "canary_absent_from_public_payloads": not canary_in_public,
        "variable_unit_lengths": lengths,
        "split_integrity": True,
    }
