"""Frozen simple baselines for SEGMENTATION-02 validation only."""
from __future__ import annotations
from collections import Counter, defaultdict
from typing import Iterable
from nca.segmentation02_fixture import PublicDataset


def _stats(training: PublicDataset, max_length: int = 5):
    counts: Counter[str] = Counter()
    observers: dict[str,set[str]] = defaultdict(set)
    for row in training.observations:
        for start in range(len(row.text)):
            for end in range(start+1,min(len(row.text),start+max_length)+1):
                piece=row.text[start:end]
                counts[piece]+=1
                observers[piece].add(row.observation_id)
    return counts,observers


def _occurrences(text: str, piece: str) -> Iterable[int]:
    start=0
    while True:
        pos=text.find(piece,start)
        if pos<0: return
        yield pos
        start=pos+1


def empty_predictions(dataset: PublicDataset):
    return {row.observation_id: [] for row in dataset.observations}


def frequency_predictions(training: PublicDataset, target: PublicDataset,
                          min_occurrences: int=4, min_observations: int=2,
                          max_length: int=5):
    counts,observers=_stats(training,max_length)
    candidates={p for p,c in counts.items()
                if c>=min_occurrences and len(observers[p])>=min_observations}
    return {row.observation_id: sorted({
        (pos,pos+len(piece)) for piece in candidates
        for pos in _occurrences(row.text,piece)
    }) for row in target.observations}


def fixed_length_predictions(target: PublicDataset, length: int=2):
    if type(length) is not int or length<1: raise ValueError("length must be positive")
    return {row.observation_id:[(i,i+length) for i in range(len(row.text)-length+1)]
            for row in target.observations}


def longest_match_predictions(training: PublicDataset, target: PublicDataset,
                               min_occurrences: int=3,min_observations: int=2,
                               max_length: int=5):
    counts,observers=_stats(training,max_length)
    candidates=[p for p,c in counts.items()
                if c>=min_occurrences and len(observers[p])>=min_observations]
    candidates.sort(key=lambda p:(-len(p),p))
    output={}
    for row in target.observations:
        spans=[]; cursor=0
        while cursor<len(row.text):
            match=next((p for p in candidates if row.text.startswith(p,cursor)),None)
            if match is None: cursor+=1
            else:
                spans.append((cursor,cursor+len(match))); cursor+=len(match)
        output[row.observation_id]=spans
    return output
