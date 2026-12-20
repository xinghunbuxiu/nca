"""SEGMENTATION-11 adjudicator qualification gate (isolated research component).

This module evaluates pre-registered qualification answers against a separately
held reference set. It does not establish objective correctness or independence.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any

SCHEMA = "NCA-SEG11-ADJUDICATOR-QUALIFICATION-01"
ITEM_CLASSES = {"UNAMBIGUOUS", "MULTI_VALID", "UNKNOWN"}
ANSWERS = {"UNIT", "NOT_UNIT", "AMBIGUOUS", "UNSURE"}
_REQUIRED_ITEM = {"item_id", "context_family_id", "raw_text", "context", "item_class"}
_REQUIRED_POLICY = {
    "protocol_version", "language_scope", "min_items", "min_per_class", "min_exact_agreement",
    "min_ambiguity_preservation", "max_false_certainty",
}


class QualificationError(ValueError):
    pass


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _nonblank(value: Any, field: str, limit: int = 5000) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip() or len(value) > limit:
        raise QualificationError(f"{field} must be non-blank, trimmed, bounded text")
    return value


def prepare_qualification(*, items: list[dict], references: dict[str, str],
                          policy: dict, target_item_ids: list[str],
                          target_context_family_ids: list[str]) -> dict:
    """Create a blind packet and separately committed reference/policy digests."""
    if not isinstance(items, list) or not items:
        raise QualificationError("qualification items must be a non-empty list")
    if not isinstance(references, dict) or not isinstance(policy, dict):
        raise QualificationError("references and policy must be objects")
    if set(policy) != _REQUIRED_POLICY:
        raise QualificationError("qualification policy has missing or unknown fields")
    _nonblank(policy["protocol_version"], "protocol_version", 100)
    _nonblank(policy["language_scope"], "language_scope", 200)
    if type(policy["min_items"]) is not int or policy["min_items"] < 1:
        raise QualificationError("min_items must be a positive integer")
    if type(policy["min_per_class"]) is not int or policy["min_per_class"] < 5:
        raise QualificationError("min_per_class must be an integer of at least 5")
    for field in ("min_exact_agreement", "min_ambiguity_preservation", "max_false_certainty"):
        value = policy[field]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise QualificationError(f"{field} must be in [0, 1]")

    target_ids, target_families = set(target_item_ids), set(target_context_family_ids)
    if len(target_ids) != len(target_item_ids) or len(target_families) != len(target_context_family_ids):
        raise QualificationError("target identifiers must be unique")
    seen_ids, seen_families = set(), set()
    blind_items = []
    for item in items:
        if not isinstance(item, dict) or set(item) != _REQUIRED_ITEM:
            raise QualificationError("each item must contain exactly the declared item fields")
        item_id = _nonblank(item["item_id"], "item_id", 200)
        family = _nonblank(item["context_family_id"], "context_family_id", 200)
        _nonblank(item["raw_text"], "raw_text")
        _nonblank(item["context"], "context")
        if item["item_class"] not in ITEM_CLASSES:
            raise QualificationError("unsupported item_class")
        if item_id in seen_ids or family in seen_families:
            raise QualificationError("qualification item IDs and context families must be unique")
        if item_id in target_ids or family in target_families:
            raise QualificationError("qualification and target IDs/context families must be disjoint")
        seen_ids.add(item_id)
        seen_families.add(family)
        blind_items.append({key: item[key] for key in sorted(_REQUIRED_ITEM)})

    if set(references) != seen_ids:
        raise QualificationError("reference keys must exactly match qualification item IDs")
    for item_id, answer in references.items():
        if answer not in ANSWERS:
            raise QualificationError(f"invalid reference answer for {item_id}")
        item_class = next(item["item_class"] for item in blind_items if item["item_id"] == item_id)
        if item_class == "UNAMBIGUOUS" and answer not in {"UNIT", "NOT_UNIT"}:
            raise QualificationError("UNAMBIGUOUS reference must be UNIT or NOT_UNIT")
        if item_class == "MULTI_VALID" and answer != "AMBIGUOUS":
            raise QualificationError("MULTI_VALID reference must preserve AMBIGUOUS")
        if item_class == "UNKNOWN" and answer != "UNSURE":
            raise QualificationError("UNKNOWN reference must be UNSURE")

    return {
        "schema": SCHEMA,
        "protocol_version": policy["protocol_version"],
        "blind_packet": {"schema": SCHEMA, "protocol_version": policy["protocol_version"],
                         "items": blind_items},
        "blind_packet_sha256": _digest({"schema": SCHEMA, "protocol_version": policy["protocol_version"],
                                         "items": blind_items}),
        "reference_sha256": _digest(references),
        "policy": dict(policy),
        "policy_sha256": _digest(policy),
        "item_count": len(blind_items),
    }


def evaluate_qualification(*, prepared: dict, answers: dict[str, str],
                           references: dict[str, str], adjudicator_id: str,
                           target_payload: dict | None = None) -> dict:
    """Evaluate only qualification answers; target payload is rejected, never scored."""
    if target_payload is not None:
        raise QualificationError("target payload must never enter qualification evaluation")
    if not isinstance(prepared, dict) or prepared.get("schema") != SCHEMA:
        raise QualificationError("unsupported qualification manifest")
    if _digest(references) != prepared.get("reference_sha256"):
        raise QualificationError("reference set digest mismatch")
    if _digest(prepared.get("policy")) != prepared.get("policy_sha256"):
        raise QualificationError("pre-registered policy digest mismatch")
    _nonblank(adjudicator_id, "adjudicator_id", 200)
    if not isinstance(answers, dict):
        raise QualificationError("answers must be an object")
    packet_items = prepared["blind_packet"]["items"]
    ids = {item["item_id"] for item in packet_items}
    if set(answers) != ids:
        raise QualificationError("answers must cover each qualification item exactly once")
    if set(references) != ids:
        raise QualificationError("reference set does not match qualification packet")
    if any(answer not in ANSWERS for answer in answers.values()):
        raise QualificationError("unsupported adjudicator answer")

    counts = {name: 0 for name in ("UNAMBIGUOUS", "MULTI_VALID", "UNKNOWN")}
    exact = ambiguity_preserved = false_certainty = abstentions = 0
    confusion: dict[str, dict[str, int]] = {}
    for item in packet_items:
        item_id, klass = item["item_id"], item["item_class"]
        expected, actual = references[item_id], answers[item_id]
        counts[klass] += 1
        confusion.setdefault(expected, {}).setdefault(actual, 0)
        confusion[expected][actual] += 1
        if klass == "UNAMBIGUOUS":
            exact += int(actual == expected)
        elif klass == "MULTI_VALID":
            ambiguity_preserved += int(actual == "AMBIGUOUS")
        else:
            false_certainty += int(actual != "UNSURE")
        abstentions += int(actual == "UNSURE")

    unambiguous_n = counts["UNAMBIGUOUS"]
    ambiguous_n = counts["MULTI_VALID"]
    unknown_n = counts["UNKNOWN"]
    total = len(packet_items)
    exact_rate = exact / unambiguous_n if unambiguous_n else None
    ambiguity_rate = ambiguity_preserved / ambiguous_n if ambiguous_n else None
    false_rate = false_certainty / unknown_n if unknown_n else None
    policy = prepared["policy"]
    enough = (total >= policy["min_items"] and min(unambiguous_n, ambiguous_n, unknown_n) >= policy["min_per_class"])
    if not enough:
        status = "INSUFFICIENT_QUALIFICATION_SAMPLE"
    else:
        passed = (exact_rate >= policy["min_exact_agreement"]
                  and ambiguity_rate >= policy["min_ambiguity_preservation"]
                  and false_rate <= policy["max_false_certainty"])
        status = "PASS" if passed else "FAIL"

    def wilson(successes: int, n: int) -> dict | None:
        if n == 0:
            return None
        z = 1.959963984540054
        p = successes / n
        denom = 1 + z * z / n
        center = (p + z * z / (2 * n)) / denom
        margin = z * math.sqrt((p * (1 - p) / n) + z * z / (4 * n * n)) / denom
        return {"lower_95": max(0.0, center - margin), "upper_95": min(1.0, center + margin)}

    return {
        "schema": SCHEMA,
        "adjudicator_id": adjudicator_id,
        "protocol_version": prepared["protocol_version"],
        "qualification_status": status,
        "sample": {"total": total, "by_class": counts},
        "metrics": {
            "exact_agreement_unambiguous": exact_rate,
            "exact_agreement_interval_95": wilson(exact, unambiguous_n),
            "ambiguity_preservation_rate": ambiguity_rate,
            "ambiguity_preservation_interval_95": wilson(ambiguity_preserved, ambiguous_n),
            "false_certainty_rate_unknown": false_rate,
            "false_certainty_interval_95": wilson(false_certainty, unknown_n),
            "abstention_rate": abstentions / total,
            "confusion_counts": confusion,
        },
        "qualification_manifest_sha256": _digest({
            "blind_packet_sha256": prepared["blind_packet_sha256"],
            "reference_sha256": prepared["reference_sha256"],
            "policy_sha256": prepared["policy_sha256"],
        }),
        "target_outcomes_used": False,
        "independence_established": False,
        "limitations": [
            "Qualification is scoped to this protocol version and language/task scope.",
            "A PASS is not proof of objective correctness, independence, or future reliability.",
            "The deterministic fixture does not provide OS-level process isolation.",
        ],
    }
