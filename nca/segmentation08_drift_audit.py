"""SEGMENTATION-08 coordinator: isolated retrospective transfer/drift audit."""
from __future__ import annotations
import json
import os
import subprocess
import sys
from typing import Mapping, Sequence
from nca.segmentation07_process import run_calibration_target_separation


def _run_evaluator(payload: dict, timeout_seconds: float) -> dict:
    completed = subprocess.run(
        [sys.executable, "-m", "nca.segmentation08_drift_evaluator_worker"],
        input=json.dumps(payload, sort_keys=True).encode(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout_seconds,
        close_fds=True,
        env={"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.getcwd()},
        check=False,
    )
    if completed.returncode:
        raise RuntimeError("SEGMENTATION-08 evaluator failed: " + completed.stderr.decode("utf-8", "replace")[-2000:])
    try:
        result = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("SEGMENTATION-08 evaluator returned invalid JSON") from exc
    if not isinstance(result, dict):
        raise RuntimeError("SEGMENTATION-08 evaluator returned non-object")
    return result


def run_transfer_drift_audit(
    calibration_records: Sequence[Mapping[str, str]],
    source_groups: dict[str, str],
    calibration_context_ids: Sequence[str],
    target_observations: Sequence[Mapping],
    target_gold: Mapping[str, str],
    *,
    alpha_prior: float = 1.0,
    beta_prior: float = 1.0,
    timeout_seconds: float = 5.0,
) -> dict:
    separated = run_calibration_target_separation(
        calibration_records, source_groups, calibration_context_ids,
        target_observations, alpha_prior=alpha_prior, beta_prior=beta_prior,
        timeout_seconds=timeout_seconds,
    )
    estimates = separated["calibration_result"]["source_estimates"]
    # Gold is passed only to a distinct evaluator subprocess, never to calibration or target worker.
    evaluator_payload = {
        "schema_version": 1,
        "observations": [
            {"target_id": row["target_id"], "response_pattern": row["response_pattern"]}
            for row in separated["target_result"]["observations"]
        ],
        "target_gold": dict(target_gold),
        "source_estimates": estimates,
    }
    audit = _run_evaluator(evaluator_payload, timeout_seconds)
    return {
        "calibration_result": separated["calibration_result"],
        "target_result": separated["target_result"],
        "target_public_payload": separated["target_public_payload"],
        "evaluator_payload_keys": sorted(evaluator_payload),
        "transfer_audit": audit,
        "boundary_audit": {
            **separated["boundary_audit"],
            "target_gold_in_target_payload": False,
            "target_gold_in_calibration_payload": False,
            "target_gold_sent_only_to_evaluator": True,
            "evaluator_returns_aggregate_only": audit.get("per_example_correctness_returned") is False,
        },
    }
