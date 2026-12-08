"""Validation-only SEGMENTATION-04 evaluator process boundary.

Private labels travel over a dedicated inherited pipe; predictions travel over
stdin. The worker emits aggregate metrics only. This is process separation,
not an OS sandbox against hostile code running under the same account.
"""
from __future__ import annotations
import json
import os
import subprocess
import sys

from nca.segmentation04_fixture import Segmentation04Fixture


def evaluate_segmentation04_predictions(
    fixture: Segmentation04Fixture,
    predictions,
    timeout_seconds: float = 5.0,
) -> dict:
    if not isinstance(fixture, Segmentation04Fixture):
        raise ValueError("fixture must be Segmentation04Fixture")
    hidden = [{
        "case_id": row.case_id,
        "accepted_alternatives": [[list(span) for span in alt]
                                  for alt in row.accepted_alternatives],
        "inventory_complete": row.inventory_complete,
        "scenario": row.scenario,
    } for row in fixture._hidden_cases]
    request = {"split": "validation", "predictions": list(predictions)}
    read_fd, write_fd = os.pipe()
    proc = None
    try:
        proc = subprocess.Popen(
            [sys.executable, "-m", "nca.segmentation04_evaluator_worker",
             "--gold-fd", str(read_fd)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            close_fds=True, pass_fds=(read_fd,),
            env={"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.getcwd()},
        )
        os.close(read_fd)
        read_fd = -1
        with os.fdopen(write_fd, "wb") as stream:
            write_fd = -1
            stream.write(json.dumps(hidden).encode("utf-8"))
        stdout, stderr = proc.communicate(
            json.dumps(request).encode("utf-8"), timeout=timeout_seconds
        )
        if proc.returncode != 0:
            raise RuntimeError("SEGMENTATION-04 evaluator failed: " +
                               stderr.decode("utf-8", errors="replace")[-2000:])
        result = json.loads(stdout.decode("utf-8"))
        if (result.get("split") != "validation"
                or result.get("gold_labels_disclosed") != 0
                or result.get("per_case_results_disclosed") is not False):
            raise RuntimeError("invalid aggregate-only evaluator response")
        return result
    except subprocess.TimeoutExpired as exc:
        if proc is not None:
            proc.kill()
            proc.communicate()
        raise TimeoutError("SEGMENTATION-04 evaluator timed out") from exc
    finally:
        if read_fd >= 0:
            os.close(read_fd)
        if write_fd >= 0:
            os.close(write_fd)
