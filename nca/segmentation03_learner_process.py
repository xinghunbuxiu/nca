"""Isolated public-input runner for SEGMENTATION-03 proposal learners.

This is a process/API boundary, not an OS security sandbox.
"""
from __future__ import annotations

import json
import os
import subprocess
from typing import Mapping, Sequence

from nca.segmentation03_proposal import (
    public_observation_digest,
    validate_candidate_proposal,
)


def build_public_proposal_payload(observations: Mapping[str, str]) -> dict:
    digest = public_observation_digest(observations)
    return {
        "schema_version": 1,
        "input_digest": digest,
        "observations": [
            {"observation_id": oid, "text": text}
            for oid, text in sorted(observations.items())
        ],
    }


def run_proposal_learner(
    observations: Mapping[str, str],
    command: Sequence[str],
    timeout_seconds: float = 10.0,
) -> dict:
    """Run a learner with public observations only and validate its JSON proposal."""
    if (not isinstance(command, Sequence) or isinstance(command, (str, bytes))
            or not command or any(not isinstance(x, str) or not x for x in command)):
        raise ValueError("command must be a non-empty sequence of non-empty strings")
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")

    payload = build_public_proposal_payload(observations)
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    env = {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.getcwd()}
    try:
        completed = subprocess.run(
            list(command), input=encoded, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=timeout_seconds, check=False,
            close_fds=True, env=env,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("proposal learner timed out") from exc
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", errors="replace")[-2000:]
        raise RuntimeError("proposal learner failed: " + detail)
    try:
        proposal = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("proposal learner returned invalid JSON") from exc

    validated = validate_candidate_proposal(observations, proposal, payload["input_digest"])
    return {
        "public_payload": payload,
        "proposal": proposal,
        "validated_proposal": validated,
        "process": {"returncode": completed.returncode},
    }
