"""Append-only, occurrence-scoped feedback ledger for SEGMENTATION-03.

Feedback is evidence about one exact occurrence. It is never silently promoted
into a global dictionary entry.
"""
from __future__ import annotations
from dataclasses import asdict,dataclass
import json
from typing import Mapping


_ALLOWED={"UNIT_HERE","NOT_UNIT_HERE","UNSURE"}


@dataclass(frozen=True)
class OccurrenceFeedback:
    event_id:str
    sequence:int
    observation_id:str
    start:int
    end:int
    judgment:str
    source_id:str
    reason:str=""


class OccurrenceFeedbackLedger:
    def __init__(self, observations:Mapping[str,str]):
        if not observations or any(not isinstance(k,str) or not isinstance(v,str) or not v
                                   for k,v in observations.items()):
            raise ValueError("observations must map non-empty IDs to non-empty text")
        self._observations=dict(observations)
        self._events:list[OccurrenceFeedback]=[]
        self._event_ids:set[str]=set()

    def append(self,event:OccurrenceFeedback)->dict:
        if not isinstance(event,OccurrenceFeedback):
            raise ValueError("event must be OccurrenceFeedback")
        if not event.event_id or event.event_id in self._event_ids:
            raise ValueError("event_id must be non-empty and unique")
        if type(event.sequence) is not int or event.sequence!=len(self._events)+1:
            raise ValueError("event sequence must be the next contiguous integer")
        if event.observation_id not in self._observations:
            raise ValueError("unknown observation_id")
        text=self._observations[event.observation_id]
        if (type(event.start) is not int or type(event.end) is not int
            or event.start<0 or event.end<=event.start or event.end>len(text)):
            raise ValueError("feedback span must be a valid in-range integer pair")
        if event.judgment not in _ALLOWED:
            raise ValueError("unsupported feedback judgment")
        if not event.source_id:
            raise ValueError("source_id must be non-empty")
        self._events.append(event)
        self._event_ids.add(event.event_id)
        return self.occurrence_status(event.observation_id,event.start,event.end)

    def occurrence_status(self,observation_id:str,start:int,end:int)->dict:
        if observation_id not in self._observations:
            raise ValueError("unknown observation_id")
        text=self._observations[observation_id]
        if type(start) is not int or type(end) is not int or start<0 or end<=start or end>len(text):
            raise ValueError("query span must be a valid in-range integer pair")
        matching=[e for e in self._events if (e.observation_id,e.start,e.end)==(observation_id,start,end)]
        decisive={e.judgment for e in matching if e.judgment!="UNSURE"}
        if decisive=={"UNIT_HERE","NOT_UNIT_HERE"}: status="CONFLICT"
        elif decisive=={"UNIT_HERE"}: status="SUPPORTED_HERE"
        elif decisive=={"NOT_UNIT_HERE"}: status="REJECTED_HERE"
        elif matching: status="UNKNOWN"
        else: status="UNREVIEWED"
        return {
            "observation_id":observation_id,"start":start,"end":end,
            "surface":text[start:end],"status":status,
            "evidence_event_ids":[e.event_id for e in matching],
            "sources":sorted({e.source_id for e in matching}),
        }

    def surface_status(self,surface:str)->dict:
        if not isinstance(surface,str) or not surface:
            raise ValueError("surface must be non-empty")
        occurrences={}
        for oid,text in self._observations.items():
            start=0
            while True:
                pos=text.find(surface,start)
                if pos<0: break
                occurrences[(oid,pos,pos+len(surface))]=self.occurrence_status(oid,pos,pos+len(surface))["status"]
                start=pos+1
        statuses=set(occurrences.values())
        if "CONFLICT" in statuses: aggregate="CONFLICTING_OCCURRENCE_EVIDENCE"
        elif "SUPPORTED_HERE" in statuses and "REJECTED_HERE" in statuses: aggregate="CONTEXT_DEPENDENT"
        elif "SUPPORTED_HERE" in statuses: aggregate="HAS_SUPPORTED_OCCURRENCE"
        elif "REJECTED_HERE" in statuses: aggregate="HAS_REJECTED_OCCURRENCE"
        elif "UNKNOWN" in statuses: aggregate="UNRESOLVED"
        else: aggregate="UNREVIEWED"
        return {"surface":surface,"status":aggregate,"occurrence_count":len(occurrences),
                "occurrence_status_counts":{s:sum(1 for x in statuses_list if x==s)
                    for s in sorted(statuses) for statuses_list in [list(occurrences.values())]}}

    def events(self)->tuple[OccurrenceFeedback,...]:
        return tuple(self._events)

    def snapshot(self)->dict:
        return {"schema_version":1,"events":[asdict(e) for e in self._events]}

    @classmethod
    def restore(cls,observations:Mapping[str,str],snapshot:dict)->"OccurrenceFeedbackLedger":
        if not isinstance(snapshot,dict) or set(snapshot)!={"schema_version","events"} or snapshot["schema_version"]!=1:
            raise ValueError("invalid feedback snapshot schema")
        ledger=cls(observations)
        for raw in snapshot["events"]:
            if not isinstance(raw,dict) or set(raw)!={"event_id","sequence","observation_id","start","end","judgment","source_id","reason"}:
                raise ValueError("invalid feedback event schema")
            ledger.append(OccurrenceFeedback(**raw))
        return ledger
