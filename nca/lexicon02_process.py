"""Trusted harness for the isolated LEXICON-02 evaluator worker.

The worker receives gold records over an inherited one-way pipe. Predictions
are sent over stdin. Learner processes are not launched with this pipe or its
descriptor. This is process separation, not an OS security sandbox.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import Mapping, Sequence

from nca.lexicon02_fixture import GeneratedFixture


def _gold_payload(fixture: GeneratedFixture) -> bytes:
    records = fixture.evaluator._HiddenEvaluator__records
    payload = [
        {
            "observation_id": item.observation_id,
            "target_span": list(item.target_span),
            "concept_id": item.concept_id,
            "family_id": item.family_id,
            "split": item.split,
        }
        for item in records
    ]
    return json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")


def evaluate_in_isolated_process(
    fixture: GeneratedFixture,
    *,
    segmentation_predictions: Mapping[str, Sequence[tuple[int, int]]] | None = None,
    grounding_predictions: Mapping[str, str] | None = None,
    timeout_seconds: float = 5.0,
) -> dict:
    """Send gold through a private pipe and predictions through worker stdin."""
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    request = {
        "segmentation_predictions": {
            key: [list(span) for span in spans]
            for key, spans in (segmentation_predictions or {}).items()
        },
        "grounding_predictions": dict(grounding_predictions or {}),
    }
    request_bytes = json.dumps(request, ensure_ascii=False, sort_keys=True).encode("utf-8")
    gold_read_fd, gold_write_fd = os.pipe()
    process = None
    try:
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "nca.lexicon02_evaluator_worker",
                "--gold-fd",
                str(gold_read_fd),
            ],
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
                "isolated evaluator failed: " + stderr.decode("utf-8", errors="replace")[-2000:]
            )
        try:
            result = json.loads(stdout.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("isolated evaluator returned invalid JSON") from exc
        if set(result) != {"segmentation", "grounding"}:
            raise RuntimeError("isolated evaluator returned unexpected fields")
        return result
    except subprocess.TimeoutExpired as exc:
        if process is not None:
            process.kill()
            process.communicate()
        raise TimeoutError("isolated evaluator timed out") from exc
    finally:
        if gold_read_fd >= 0:
            os.close(gold_read_fd)
        if gold_write_fd >= 0:
            os.close(gold_write_fd)
