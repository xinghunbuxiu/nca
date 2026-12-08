"""Process-isolated synthetic oracle adapter; validation fixture only."""
from __future__ import annotations
import json
import os
import subprocess
import sys


def query_segmentation04_oracle(fixture, public_payload, inquiries, timeout_seconds=5.0):
    hidden = [{
        "case_id": row.case_id,
        "accepted_alternatives": [[list(span) for span in alt]
                                  for alt in row.accepted_alternatives],
    } for row in fixture._hidden_cases]
    private = {"hidden_cases": hidden}
    request = {"public_cases": public_payload["cases"], "inquiries": list(inquiries)}
    read_fd, write_fd = os.pipe()
    proc = None
    try:
        proc = subprocess.Popen(
            [sys.executable, "-m", "nca.segmentation04_oracle_worker",
             "--gold-fd", str(read_fd)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            close_fds=True, pass_fds=(read_fd,),
            env={"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.getcwd()},
        )
        os.close(read_fd)
        read_fd = -1
        with os.fdopen(write_fd, "wb") as stream:
            write_fd = -1
            stream.write(json.dumps(private).encode("utf-8"))
        stdout, stderr = proc.communicate(json.dumps(request).encode("utf-8"),
                                          timeout=timeout_seconds)
        if proc.returncode != 0:
            raise RuntimeError("SEGMENTATION-04 oracle failed: " +
                               stderr.decode("utf-8", errors="replace")[-2000:])
        result = json.loads(stdout.decode("utf-8"))
        if set(result) != {"responses"} or not isinstance(result["responses"], list):
            raise RuntimeError("invalid oracle response")
        return result["responses"]
    except subprocess.TimeoutExpired as exc:
        if proc is not None:
            proc.kill()
            proc.communicate()
        raise TimeoutError("SEGMENTATION-04 oracle timed out") from exc
    finally:
        if read_fd >= 0:
            os.close(read_fd)
        if write_fd >= 0:
            os.close(write_fd)
