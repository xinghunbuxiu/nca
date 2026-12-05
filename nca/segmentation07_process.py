"""SEGMENTATION-07 trusted harness for calibration/target process separation.

This is process/API separation, not an OS sandbox. The target worker receives
only unlabelled target observations and a label-free reliability summary.
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
from typing import Mapping, Sequence


def _run_json_worker(module: str, payload: dict, timeout_seconds: float) -> dict:
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    completed = subprocess.run(
        [sys.executable, "-m", module],
        input=json.dumps(payload, ensure_ascii=False, sort_keys=True).encode(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout_seconds,
        close_fds=True,
        env={"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.getcwd()},
        check=False,
    )
    if completed.returncode:
        raise RuntimeError(module + " failed: " + completed.stderr.decode("utf-8", "replace")[-2000:])
    try:
        result = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(module + " returned invalid JSON") from exc
    if not isinstance(result, dict):
        raise RuntimeError(module + " returned non-object output")
    return result


def run_calibration_target_separation(
    calibration_records: Sequence[Mapping[str, str]],
    source_groups: dict[str, str],
    calibration_context_ids: Sequence[str],
    target_observations: Sequence[Mapping],
    *,
    alpha_prior: float = 1.0,
    beta_prior: float = 1.0,
    timeout_seconds: float = 5.0,
) -> dict:
    cal_ids = [row.get("record_id") for row in calibration_records]
    target_ids = [row.get("target_id") for row in target_observations]
    if len(set(cal_ids)) != len(cal_ids) or len(set(target_ids)) != len(target_ids):
        raise ValueError("calibration and target IDs must be unique")
    if set(cal_ids) & set(target_ids):
        raise ValueError("calibration and target identifiers overlap")
    if set(calibration_context_ids) & {row.get("context_id") for row in target_observations}:
        raise ValueError("calibration and target context families overlap")
    calibration_payload = {
        "schema_version": 1,
        "records": [dict(row) for row in calibration_records],
        "source_groups": dict(source_groups),
        "prior": {"alpha": alpha_prior, "beta": beta_prior},
    }
    calibration_result = _run_json_worker(
        "nca.segmentation07_calibration_worker", calibration_payload, timeout_seconds
    )
    estimates = calibration_result.get("source_estimates")
    if not isinstance(estimates, dict) or calibration_result.get("target_evidence_used") is not False:
        raise RuntimeError("calibration worker returned invalid or target-contaminated result")
    # Pass only the fields needed by the target worker; never pass calibration records or labels.
    public_reliability = {
        "method": calibration_result["method"],
        "source_estimates": estimates,
        "group_sizes": calibration_result["group_sizes"],
    }
    target_payload = {
        "schema_version": 1,
        "target_observations": [dict(row) for row in target_observations],
        "source_reliability": public_reliability,
    }
    encoded_target = json.dumps(target_payload, ensure_ascii=False, sort_keys=True)
    forbidden = ("adjudicated", "calibration_records", "calibration_context_ids",
                 "target_gold", "gold_labels", "family_id", "split", "canary")
    if any(token in encoded_target for token in forbidden):
        raise ValueError("private calibration/target metadata detected in target payload")
    target_result = _run_json_worker(
        "nca.segmentation07_target_worker", target_payload, timeout_seconds
    )
    if (target_result.get("calibration_labels_received") is not False
            or target_result.get("target_labels_received") is not False
            or target_result.get("majority_vote_used") is not False):
        raise RuntimeError("target worker violated no-label/no-majority contract")
    return {
        "calibration_result": calibration_result,
        "target_public_payload": target_payload,
        "target_result": target_result,
        "boundary_audit": {
            "calibration_record_count": len(calibration_records),
            "target_observation_count": len(target_observations),
            "calibration_labels_in_target_payload": False,
            "target_labels_in_target_payload": False,
            "calibration_ids_disjoint": not bool(set(cal_ids) & set(target_ids)),
            "context_families_disjoint": not bool(set(calibration_context_ids) &
                                                  {row.get("context_id") for row in target_observations}),
            "process_boundary": "SUBPROCESS_API_BOUNDARY_NOT_OS_SANDBOX",
        },
    }
