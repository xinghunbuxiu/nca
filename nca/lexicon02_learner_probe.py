"""No-learning protocol probe: validates public input and emits empty predictions."""
from __future__ import annotations

import json
import os
import sys


def main() -> int:
    request = json.loads(sys.stdin.buffer.read(2_000_000).decode("utf-8"))
    if set(request) != {"schema_version", "training_observations", "heldout_observations"}:
        raise ValueError("unexpected learner input fields")
    if request["schema_version"] != 1:
        raise ValueError("unsupported learner input schema")
    for key in ("training_observations", "heldout_observations"):
        if not isinstance(request[key], list):
            raise ValueError("observation collection must be a list")
        for row in request[key]:
            if set(row) != {"observation_id", "text"}:
                raise ValueError("observation contains non-public fields")
            if not isinstance(row["observation_id"], str) or not isinstance(row["text"], str):
                raise ValueError("invalid public observation")
    extra_fds = []
    proc_fd = "/proc/self/fd"
    if os.path.isdir(proc_fd):
        for name in os.listdir(proc_fd):
            try:
                fd = int(name)
                if fd > 2:
                    os.readlink(os.path.join(proc_fd, name))
                    extra_fds.append(fd)
            except (ValueError, FileNotFoundError, PermissionError):
                continue
    predictions = {
        row["observation_id"]: []
        for row in request["heldout_observations"]
    }
    print(json.dumps({
        "schema_valid": True,
        "training_count": len(request["training_observations"]),
        "heldout_count": len(request["heldout_observations"]),
        "predictions": predictions,
        "unexpected_extra_fds": extra_fds,
    }, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
