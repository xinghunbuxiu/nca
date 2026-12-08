"""SEGMENTATION-02 candidate projection and UNKNOWN abstention hypothesis.

This wraps the frozen raw-substring candidate induction method with an
overlap-aware interval selector and a separately tunable abstention rule.
It remains statistical candidate discovery, not semantic learning.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Sequence
from nca.segmentation01_candidate_discovery import discover_expression_candidates
from nca.segmentation02_fixture import PublicDataset


@dataclass(frozen=True)
class Candidate02Result:
    candidates: tuple
    predictions: dict[str, tuple[tuple[int,int],...]]
    abstentions: dict[str,bool]
    abstention_reasons: dict[str,str]

    def to_dict(self):
        return {
            "candidate_count":len(self.candidates),
            "candidate_surfaces":[c.surface for c in self.candidates],
            "predictions":{k:[list(x) for x in v] for k,v in self.predictions.items()},
            "abstentions":dict(self.abstentions),
            "abstention_reasons":dict(self.abstention_reasons),
            "method":"candidate01_evidence_plus_weighted_nonoverlap_and_count_abstention_v1",
        }


def _weighted_nonoverlap(spans: Sequence[tuple[int,int,float]]):
    """Maximum-weight non-overlapping interval set; deterministic tie-breaking."""
    ordered=sorted(spans,key=lambda x:(x[1],x[0],-x[2]))
    ends=[x[1] for x in ordered]
    previous=[]
    for i,(start,end,weight) in enumerate(ordered):
        j=i-1
        while j>=0 and ends[j]>start: j-=1
        previous.append(j)
    best=[0.0]*(len(ordered)+1)
    take=[False]*(len(ordered)+1)
    for i,item in enumerate(ordered,1):
        include=item[2]+best[previous[i-1]+1]
        exclude=best[i-1]
        if include>exclude:
            best[i]=include; take[i]=True
        else:
            best[i]=exclude
    selected=[]
    i=len(ordered)
    while i>0:
        if take[i] and ordered[i-1][2]+best[previous[i-1]+1]>=best[i]-1e-12:
            selected.append(ordered[i-1])
            i=previous[i-1]+1
        else:
            i-=1
    return tuple(sorted(((a,b) for a,b,_ in selected)))


def discover_segmentation02_candidates(
    training: PublicDataset, target: PublicDataset, *,
    min_occurrences: int=3, min_distinct_observations: int=2,
    min_left_context_diversity: int=2, min_right_context_diversity: int=2,
    max_candidates: int=64, length_bonus: float=0.25,
    min_supported_spans_for_abstention: int=2,
) -> Candidate02Result:
    if type(min_supported_spans_for_abstention) is not int or min_supported_spans_for_abstention<0:
        raise ValueError("min_supported_spans_for_abstention must be a non-negative integer")
    if type(length_bonus) not in (int,float) or length_bonus<0:
        raise ValueError("length_bonus must be non-negative")
    base=discover_expression_candidates(
        training,target,min_length=1,max_length=5,
        min_occurrences=min_occurrences,
        min_distinct_observations=min_distinct_observations,
        min_left_context_diversity=min_left_context_diversity,
        min_right_context_diversity=min_right_context_diversity,
        max_candidates=max_candidates,
    )
    by_surface={c.surface:c for c in base.candidates}
    predictions={}
    abstentions={}
    reasons={}
    for row in target.observations:
        weighted=[]
        for surface,candidate in by_surface.items():
            start=0
            while True:
                pos=row.text.find(surface,start)
                if pos<0: break
                weight=candidate.score+length_bonus*len(surface)
                weighted.append((pos,pos+len(surface),weight))
                start=pos+1
        selected=_weighted_nonoverlap(weighted)
        predictions[row.observation_id]=selected
        supported=sum(1 for a,b in selected if b-a>=2)
        abstain=supported<min_supported_spans_for_abstention
        abstentions[row.observation_id]=abstain
        if abstain:
            reasons[row.observation_id]="INSUFFICIENT_INDEPENDENT_MULTI_CODEPOINT_CANDIDATES"
    return Candidate02Result(base.candidates,predictions,abstentions,reasons)
