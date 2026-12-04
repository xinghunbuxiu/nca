"""Run the LEXICON-02 data/evaluator isolation gate; no learner is implemented."""
from __future__ import annotations
import hashlib
import json
from nca.lexicon02_process import evaluate_in_isolated_process
from nca.lexicon02_learner_process import run_protocol_probe
from nca.lexicon02_fixture import (
    audit_learner_payload, audit_split_integrity, generate_fixture,
)


def main() -> None:
    fixture = generate_fixture(20261204)
    train_bytes = fixture.training_input.to_json().encode("utf-8")
    heldout_bytes = fixture.heldout_input.to_json().encode("utf-8")
    train_audit = audit_learner_payload(
        fixture.training_input,
        forbidden_values=("hidden-concept-", "train-template-", "heldout-template-"))
    split_audit = audit_split_integrity(fixture)
    learner_probe = run_protocol_probe(fixture)
    probe_result = learner_probe["probe_result"]
    isolated = evaluate_in_isolated_process(
        fixture,
        segmentation_predictions=probe_result["predictions"],
        grounding_predictions={},
    )
    segmentation = isolated["segmentation"]
    grounding = isolated["grounding"]
    report = {
        "experiment": "NCA-3.0-LEXICON-02-DATA-GATE",
        "classification": "fixture_and_hidden_evaluator_isolation; no learner",
        "seed": 20261204,
        "training": train_audit,
        "split": split_audit,
        "heldout_cases": len(fixture.heldout_input.observations),
        "learner_process_probe": {
            "schema_valid": probe_result["schema_valid"],
            "training_count": probe_result["training_count"],
            "heldout_count": probe_result["heldout_count"],
            "unexpected_extra_fds": probe_result["unexpected_extra_fds"],
            "prediction_count": len(probe_result["predictions"]),
            "learning_implemented": False,
        },
        "learner_payload_sha256": hashlib.sha256(train_bytes).hexdigest(),
        "heldout_payload_sha256": hashlib.sha256(heldout_bytes).hexdigest(),
        "segmentation_evaluator_smoke": segmentation,
        "grounding_evaluator_smoke": grounding,
        "checks": {
            "payload_schema_allowlisted": train_audit["schema_valid"],
            "hidden_fields_absent": not train_audit["hidden_fields_exposed"],
            "train_heldout_disjoint": split_audit["split_integrity"],
            "learner_process_public_input_only": (
                probe_result["schema_valid"]
                and probe_result["unexpected_extra_fds"] == []),
            "no_gold_labels_disclosed": (
                segmentation["gold_labels_disclosed"] == 0
                and grounding["gold_labels_disclosed"] == 0),
        },
        "limitations": [
            "Synthetic micro-corpus only; no claim about real Chinese.",
            "Python object separation is not a security sandbox against hostile code.",
            "No segmentation or grounding learner is implemented.",
            "No semantic understanding or transfer is measured.",
            "The learner process is a no-learning protocol probe, not a learner.",
            "This gate tests protocol boundaries, not learning quality.",
        ],
    }
    report["all_passed"] = all(report["checks"].values())
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
