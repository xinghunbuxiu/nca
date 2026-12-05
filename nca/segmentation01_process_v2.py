"""Trusted harness for isolated SEGMENTATION-01 v2 evaluation.

Gold records travel only through a private inherited pipe to the evaluator worker.
Predictions travel through stdin. This is process separation, not an OS sandbox.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import Mapping, Sequence

from nca.segmentation01_fixture_v2 import Segmentation01Fixture


def _gold_payload(fixture: Segmentation01Fixture) -> bytes:
    records = fixture.evaluator._HiddenSegmentationEvaluator__records
    payload = [
        {
            "observation_id": row.observation_id,
            "target_spans": [list(span) for span in row.target_spans],
            "family_id": row.family_id,
            "split": row.split,
            "known_expression_case": row.known_expression_case,
            "text_length": row.text_length,
        }
        for row in records
    ]
    return json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")


def evaluate_segmentation01_in_isolated_process(
    fixture: Segmentation01Fixture,
    predictions: Mapping[str, Sequence[tuple[int, int]]],
    timeout_seconds: float = 5.0,
) -> dict:
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    request = {
        "predictions": {
            oid: [list(span) for span in spans]
            for oid, spans in predictions.items()
        }
    }
    request_bytes = json.dumps(request, ensure_ascii=False, sort_keys=True).encode("utf-8")
    gold_read_fd, gold_write_fd = os.pipe()
    process = None
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "nca.segmentation01_evaluator_worker_v2",
             "--gold-fd", str(gold_read_fd)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            close_fds=True,
            pass_fds=(gold_read_fd,),
            env={"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.getcwd()},
        )
        os.close(gold_read_fd)
        gold_read_fd = -1
        with os.fdopen(gold_write_fd, "wb") as gold_pipe:
            gold_write_fd = -1
            gold_pipe.write(_gold_payload(fixture))
        stdout, stderr = process.communicate(request_bytes, timeout=timeout_seconds)
        if process.returncode != 0:
            raise RuntimeError(
                "isolated segmentation evaluator failed: "
                + stderr.decode("utf-8", errors="replace")[-2000:]
            )
        try:
            result = json.loads(stdout.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("isolated segmentation evaluator returned invalid JSON") from exc
        expected = {
            "metric", "heldout_case_count", "gold_span_count", "predicted_span_count",
            "exact_span_true_positive", "exact_span_false_positive",
            "exact_span_precision", "exact_span_recall", "exact_span_f1",
            "gold_boundary_count", "predicted_boundary_count", "boundary_true_positive",
            "boundary_false_positive", "boundary_precision", "boundary_recall",
            "boundary_f1", "unseen_expression_case_count",
            "unseen_expression_false_positive_spans", "gold_labels_disclosed",
        }
        if set(result) != expected:
            raise RuntimeError("isolated segmentation evaluator returned unexpected fields")
        return result
    except subprocess.TimeoutExpired as exc:
        if process is not None:
            process.kill()
            process.communicate()
        raise TimeoutError("isolated segmentation evaluator timed out") from exc
    finally:
        if gold_read_fd >= 0:
            os.close(gold_read_fd)
        if gold_write_fd >= 0:
            os.close(gold_write_fd)
