"""Public-input process contract for future LEXICON-02 learners.

Only raw training observations and unlabeled held-out observations are sent.
This adapter is not an OS sandbox; it enforces an explicit data/API boundary.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

from nca.lexicon02_fixture import GeneratedFixture


def build_public_learner_payload(fixture: GeneratedFixture) -> dict:
    return {
        "schema_version": 1,
        "training_observations": [
            row.to_dict() for row in fixture.training_input.observations
        ],
        "heldout_observations": [
            row.to_dict() for row in fixture.heldout_input.observations
        ],
    }


def run_protocol_probe(fixture: GeneratedFixture, timeout_seconds: float = 5.0) -> dict:
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    payload = build_public_learner_payload(fixture)
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    completed = subprocess.run(
        [sys.executable, "-m", "nca.lexicon02_learner_probe"],
        input=encoded,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout_seconds,
        check=False,
        close_fds=True,
        env={"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.getcwd()},
    )
    if completed.returncode != 0:
        raise RuntimeError(
            "learner protocol probe failed: "
            + completed.stderr.decode("utf-8", errors="replace")[-2000:]
        )
    try:
        result = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("learner protocol probe returned invalid JSON") from exc
    if set(result) != {"schema_valid", "training_count", "heldout_count",
                       "predictions", "unexpected_extra_fds"}:
        raise RuntimeError("learner protocol probe returned unexpected fields")
    return {"payload": payload, "probe_result": result}
