"""Trusted SEGMENTATION-03 validation-only evaluator harness; not an OS sandbox."""
from __future__ import annotations
import json,os,subprocess,sys
from nca.segmentation03_fixture import Segmentation03Fixture


def evaluate_segmentation03_candidate_inventory(
    fixture:Segmentation03Fixture,candidate_surfaces,timeout_seconds:float=5.0
)->dict:
    records=fixture.evaluator._HiddenSegmentation03Evaluator__records
    gold=[{"observation_id":r.observation_id,"target_spans":[list(x) for x in r.target_spans],
           "family_id":r.family_id,"split":r.split,"text_length":r.text_length,
           "unknown_case":r.unknown_case} for r in records]
    request={"split":"validation","candidate_surfaces":list(candidate_surfaces),
             "validation_public":[r.to_dict() for r in fixture.validation.observations]}
    read_fd,write_fd=os.pipe(); proc=None
    try:
        proc=subprocess.Popen(
            [sys.executable,"-m","nca.segmentation03_evaluator_worker","--gold-fd",str(read_fd)],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            close_fds=True,pass_fds=(read_fd,),
            env={"PATH":os.environ.get("PATH",""),"PYTHONPATH":os.getcwd()},
        )
        os.close(read_fd);read_fd=-1
        with os.fdopen(write_fd,"wb") as stream:
            write_fd=-1;stream.write(json.dumps(gold,ensure_ascii=False).encode())
        stdout,stderr=proc.communicate(json.dumps(request,ensure_ascii=False).encode(),
                                       timeout=timeout_seconds)
        if proc.returncode!=0:
            raise RuntimeError("SEGMENTATION-03 evaluator failed: "+
                               stderr.decode("utf-8",errors="replace")[-2000:])
        result=json.loads(stdout.decode())
        if result.get("split")!="validation" or result.get("gold_labels_disclosed")!=0:
            raise RuntimeError("invalid SEGMENTATION-03 aggregate result")
        return result
    except subprocess.TimeoutExpired as exc:
        if proc is not None: proc.kill();proc.communicate()
        raise TimeoutError("SEGMENTATION-03 evaluator timed out") from exc
    finally:
        if read_fd>=0:os.close(read_fd)
        if write_fd>=0:os.close(write_fd)
