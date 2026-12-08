"""Trusted harness for aggregate-only SEGMENTATION-02 evaluation.

This is process separation, not an OS sandbox.
"""
from __future__ import annotations
import json, os, subprocess, sys
from typing import Mapping, Sequence
from nca.segmentation02_fixture import Segmentation02Fixture


def _gold_payload(fixture: Segmentation02Fixture) -> bytes:
    rows = fixture.evaluator._HiddenSegmentation02Evaluator__records
    payload = [{"observation_id":r.observation_id,"target_spans":[list(x) for x in r.target_spans],
                "family_id":r.family_id,"split":r.split,"unknown_case":r.unknown_case,
                "text_length":r.text_length,"canary":r.canary} for r in rows]
    return json.dumps(payload,ensure_ascii=False,sort_keys=True).encode("utf-8")


def evaluate_segmentation02_in_isolated_process(
    fixture: Segmentation02Fixture, split: str,
    predictions: Mapping[str, Sequence[tuple[int,int]]],
    abstentions: Mapping[str,bool] | None = None, timeout_seconds: float = 5.0,
) -> dict:
    if split != "validation":
        raise ValueError("this stage permits validation scoring only; final held-out remains sealed")
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    request = {"split":split,"predictions":{k:[list(x) for x in v] for k,v in predictions.items()},
               "abstentions":dict(abstentions or {})}
    read_fd, write_fd = os.pipe()
    proc = None
    try:
        proc = subprocess.Popen(
            [sys.executable,"-m","nca.segmentation02_evaluator_worker","--gold-fd",str(read_fd)],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            close_fds=True,pass_fds=(read_fd,),
            env={"PATH":os.environ.get("PATH",""),"PYTHONPATH":os.getcwd()},
        )
        os.close(read_fd); read_fd=-1
        with os.fdopen(write_fd,"wb") as stream:
            write_fd=-1; stream.write(_gold_payload(fixture))
        stdout,stderr=proc.communicate(json.dumps(request,ensure_ascii=False).encode("utf-8"),
                                       timeout=timeout_seconds)
        if proc.returncode != 0:
            raise RuntimeError("isolated SEGMENTATION-02 evaluator failed: "+
                               stderr.decode("utf-8",errors="replace")[-2000:])
        result=json.loads(stdout.decode("utf-8"))
        if result.get("split") != split or result.get("gold_labels_disclosed") != 0:
            raise RuntimeError("evaluator returned invalid aggregate result")
        if any(key in result for key in ("target_spans","family_id","canary","unknown_case")):
            raise RuntimeError("evaluator disclosed private fields")
        return result
    except subprocess.TimeoutExpired as exc:
        if proc is not None:
            proc.kill(); proc.communicate()
        raise TimeoutError("SEGMENTATION-02 evaluator timed out") from exc
    finally:
        if read_fd >= 0: os.close(read_fd)
        if write_fd >= 0: os.close(write_fd)
