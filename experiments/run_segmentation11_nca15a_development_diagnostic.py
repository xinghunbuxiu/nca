"""Run SEG-11 A/B structural diagnostics on the authored NCA-1.5a corpus.

This is a controlled development-data run, not a natural-source P2 study.
Gold annotations are deliberately excluded from the generator inputs and output.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from experiments.segmentation11_generator_adapter import run_common_input_diagnostic
from experiments.segmentation11_structural_analysis import summarize_structural_strata

DEFAULT_CORPUS = Path("data/nca_1_5a_corpus.jsonl")
DEFAULT_OUTPUT = Path("experiments/results/segmentation11_nca15a_development_diagnostic.json")


def run_development_diagnostic(corpus_path: str | Path) -> dict[str, Any]:
    path = Path(corpus_path)
    raw = path.read_bytes()
    try:
        decoded = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError("corpus must be strict UTF-8") from exc

    rows = []
    seen_ids = set()
    for line_number, line in enumerate(decoded.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSONL at line {line_number}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"corpus row {line_number} must be an object")
        observation_id = row.get("id")
        split = row.get("split")
        sentence = row.get("sentence")
        source = row.get("source")
        rights = row.get("rights")
        if not isinstance(observation_id, str) or not observation_id.strip():
            raise ValueError(f"row {line_number} has no stable ID")
        if observation_id in seen_ids:
            raise ValueError(f"duplicate observation ID: {observation_id}")
        seen_ids.add(observation_id)
        if split not in {"train", "test"}:
            raise ValueError(f"row {line_number} must use train or test split")
        if not isinstance(sentence, str) or not sentence:
            raise ValueError(f"row {line_number} has no sentence text")
        if not isinstance(source, str) or "authored" not in source.lower():
            raise ValueError(f"row {line_number} is not identified as project-authored")
        if not isinstance(rights, str) or "project-authored" not in rights.lower():
            raise ValueError(f"row {line_number} lacks project-authored rights declaration")
        # Deliberately project only ID, split, and sentence. Gold annotations,
        # phenomena, and any evaluation labels are never passed to either method.
        rows.append({"id": observation_id, "split": split, "sentence": sentence})

    training = {row["id"]: row["sentence"] for row in rows if row["split"] == "train"}
    targets = {row["id"]: row["sentence"] for row in rows if row["split"] == "test"}
    if not training or not targets:
        raise ValueError("corpus must contain non-empty train and test splits")

    diagnostic = run_common_input_diagnostic(training, targets)
    strata = summarize_structural_strata(diagnostic)
    result = {
        "schema": "NCA-SEG11-NCA15A-DEVELOPMENT-RUN-01",
        "corpus": {
            "path": path.as_posix(),
            "sha256_exact_bytes": hashlib.sha256(raw).hexdigest(),
            "row_count": len(rows),
            "training_observation_count": len(training),
            "target_observation_count": len(targets),
            "source_class": "PROJECT_AUTHORED_CONTROLLED_EXAMPLES",
            "rights_basis": "PROJECT_AUTHORED_DECLARATION_IN_SOURCE_RECORDS",
        },
        "study_scope": {
            "tier": "CONTROLLED_DEVELOPMENT_DIAGNOSTIC",
            "natural_source_material": False,
            "p2_eligible": False,
            "gold_labels_used": False,
            "human_review_performed": False,
            "linguistic_correctness_established": False,
            "method_superiority_established": False,
        },
        "diagnostic": diagnostic,
        "strata_summary": strata,
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = run_development_diagnostic(args.corpus)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    args.output.write_text(payload, encoding="utf-8", newline="\n")
    print(
        "SEG-11 controlled development diagnostic complete: "
        f"{result['corpus']['training_observation_count']} train / "
        f"{result['corpus']['target_observation_count']} test; "
        f"corpus_sha256={result['corpus']['sha256_exact_bytes']}; "
        f"output={args.output}"
    )


if __name__ == "__main__":
    main()
