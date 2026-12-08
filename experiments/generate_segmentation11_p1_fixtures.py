#!/usr/bin/env python3
"""Generate deterministic synthetic SEG-11 P1 source-alignment fixtures.

These fixtures test protocol mechanics only; they are not natural-language gold data.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

CASES = [
    ("zh_unique", "简体中文", "unique", "今天学习认知。然后继续实验。", "学习认知"),
    ("en_unique", "English", "unique", "A small model can learn from evidence.", "learn from"),
    ("zh_repeated", "简体中文", "repeated", "猫喜欢鱼，猫也喜欢阳光。", "猫"),
    ("en_repeated", "English", "repeated", "red blue red green red", "red"),
    ("zh_absent", "简体中文", "absent", "山川湖海皆有回声。", "不存在的片段"),
    ("combining", "English", "unique", "Cafe\u0301 is written with a combining mark.", "Cafe\u0301"),
    ("astral", "English", "unique", "A 🧠 can inspect 🧪 evidence.", "🧪"),
    ("crlf", "简体中文", "unique", "第一行\r\n第二行\r\n第三行", "第二行"),
    ("overlap", "English", "repeated", "ababa", "aba"),
]

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def occurrences(source: str, excerpt: str) -> list[int]:
    found, start = [], 0
    while True:
        pos = source.find(excerpt, start)
        if pos < 0:
            return found
        found.append(pos)
        start = pos + 1  # include overlapping exact matches

def build() -> dict:
    items = []
    for item_id, language, expected_class, source, excerpt in CASES:
        raw = source.encode("utf-8", errors="strict")
        decoded = raw.decode("utf-8", errors="strict")
        offsets = occurrences(decoded, excerpt)
        actual_class = "absent" if not offsets else ("unique" if len(offsets) == 1 else "repeated")
        if actual_class != expected_class:
            raise AssertionError(f"bad fixture authoring: {item_id}: {actual_class}")
        items.append({
            "item_id": item_id,
            "language": language,
            "source_text": decoded,
            "raw_source_sha256": sha(raw),
            "decoded_text_sha256": sha(decoded.encode("utf-8")),
            "excerpt_text": excerpt,
            "excerpt_sha256": sha(excerpt.encode("utf-8")),
            "occurrence_class": actual_class,
            "expected_codepoint_offsets": offsets,
            "coordinate_system": "UNICODE_CODE_POINT_ZERO_BASED_HALF_OPEN",
            "unicode_stress": (
                "combining" if item_id == "combining" else
                "astral" if item_id == "astral" else
                "crlf" if item_id == "crlf" else
                "mixed" if any(ord(c) > 127 for c in decoded) else "ascii"
            ),
        })
    return {
        "schema_version": "NCA-SEG11-P1-SYNTHETIC-01",
        "evidence_class": "SYNTHETIC_FIXTURE",
        "claim_scope": "protocol mechanics and exact source alignment on these fixtures only",
        "normalization": "NONE",
        "offset_unit": "UNICODE_CODE_POINT",
        "items": items,
    }

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", type=Path, required=True)
    args = parser.parse_args()
    payload = json.dumps(build(), ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    args.write.parent.mkdir(parents=True, exist_ok=True)
    args.write.write_text(payload, encoding="utf-8", newline="\n")
    print(f"wrote {len(CASES)} synthetic P1 fixtures: {args.write}")

if __name__ == "__main__":
    main()
