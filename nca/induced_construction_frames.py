"""Induce recurring ordered sentence frames from automatically proposed spans.

Frames are descriptive positional hypotheses only. The learner does not assign
subject/object, agent/patient, predicate, or semantic-role labels.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from typing import Mapping, Sequence


@dataclass(frozen=True)
class Span:
    surface: str
    start: int
    end: int


@dataclass(frozen=True)
class OrderedFrameTrace:
    observation_id: str
    left: Span
    center: Span
    right: Span
    left_gap: str
    right_gap: str

    def to_dict(self) -> dict:
        return asdict(self)


class UnsupervisedFrameInducer:
    """Find repeated ordered three-span frames and test lexical substitution.

    It enumerates overlapping candidate spans; only a frame trace itself must
    contain three non-overlapping spans. The center is a distributional anchor,
    not a presumed verb or predicate.
    """

    def __init__(self, *, min_distinct_outer_pairs: int = 2,
                 max_traces_per_observation: int = 5000) -> None:
        if type(min_distinct_outer_pairs) is not int or min_distinct_outer_pairs < 2:
            raise ValueError("min_distinct_outer_pairs must be an integer >= 2")
        if type(max_traces_per_observation) is not int or max_traces_per_observation < 1:
            raise ValueError("max_traces_per_observation must be a positive integer")
        self.min_distinct_outer_pairs = min_distinct_outer_pairs
        self.max_traces_per_observation = max_traces_per_observation
        self._traces: tuple[OrderedFrameTrace, ...] = ()
        self._frames: tuple[dict, ...] = ()
        self._fitted = False

    @staticmethod
    def _spans(text: str, candidates: tuple[str, ...]) -> list[Span]:
        spans = []
        for surface in candidates:
            start = 0
            while True:
                pos = text.find(surface, start)
                if pos < 0:
                    break
                spans.append(Span(surface, pos, pos + len(surface)))
                start = pos + 1
        return sorted(spans, key=lambda x: (x.start, x.end, x.surface))

    def fit(self, observations: Mapping[str, str],
            candidate_surfaces: Sequence[str]) -> dict:
        if not isinstance(observations, Mapping) or not observations:
            raise ValueError("observations must be a non-empty ID-to-text mapping")
        if isinstance(candidate_surfaces, (str, bytes)) or not isinstance(candidate_surfaces, Sequence) or not candidate_surfaces:
            raise ValueError("candidate_surfaces must be a non-empty sequence")
        candidates = tuple(sorted(set(candidate_surfaces)))
        if len(candidates) != len(candidate_surfaces) or any(not isinstance(x, str) or not x for x in candidates):
            raise ValueError("candidate surfaces must be unique non-empty strings")
        traces = []
        for oid, text in sorted(observations.items()):
            if not isinstance(oid, str) or not oid.strip() or not isinstance(text, str) or not text:
                raise ValueError("observations must contain non-empty IDs and text")
            spans = self._spans(text, candidates)
            count = 0
            for center in spans:
                lefts = [x for x in spans if x.end <= center.start]
                rights = [x for x in spans if x.start >= center.end]
                # Keep all span alternatives but cap combinatorics explicitly.
                for left in lefts:
                    for right in rights:
                        if left.start < center.start < center.end <= right.start:
                            traces.append(OrderedFrameTrace(
                                oid, left, center, right,
                                text[left.end:center.start],
                                text[center.end:right.start],
                            ))
                            count += 1
                            if count >= self.max_traces_per_observation:
                                break
                    if count >= self.max_traces_per_observation:
                        break
                if count >= self.max_traces_per_observation:
                    break

        grouped = defaultdict(list)
        for trace in traces:
            key = (trace.center.surface, trace.left_gap, trace.right_gap)
            grouped[key].append(trace)
        frames = []
        for (center, left_gap, right_gap), rows in sorted(grouped.items()):
            pairs = {(row.left.surface, row.right.surface) for row in rows}
            if len(pairs) < self.min_distinct_outer_pairs:
                continue
            frames.append({
                "frame_id": len(frames),
                "center_candidate": center,
                "left_gap": left_gap,
                "right_gap": right_gap,
                "ordered_outer_pairs": [list(x) for x in sorted(pairs)],
                "distinct_outer_pair_count": len(pairs),
                "supporting_observation_ids": sorted({x.observation_id for x in rows}),
                "trace_count": len(rows),
                "interpretation": "RECURRING_ORDERED_FRAME_HYPOTHESIS",
                "semantic_roles": "NOT_ASSIGNED",
                "center_function": "NOT_ASSIGNED",
            })
        self._traces = tuple(traces)
        self._frames = tuple(frames)
        self._fitted = True
        return {
            "observation_count": len(observations),
            "candidate_surface_count": len(candidates),
            "ordered_trace_count": len(traces),
            "induced_frame_count": len(frames),
            "frames": frames,
            "trace_records": [trace.to_dict() for trace in traces],
            "overlapping_candidate_spans_retained": True,
            "semantic_role_labels_used": False,
            "limitations": [
                "ordered slots are not subject/object or agent/patient",
                "frame induction depends on upstream span candidates",
                "exact gap matching does not yet generalize across particles or modifiers",
                "no truth-conditional or compositional meaning is inferred",
            ],
        }

    def analyze(self, observation_id: str, raw_text: str,
                candidate_surfaces: Sequence[str]) -> dict:
        if not self._fitted:
            raise ValueError("fit must be called before analyze")
        if not isinstance(observation_id, str) or not observation_id.strip() or not isinstance(raw_text, str) or not raw_text:
            raise ValueError("observation ID and raw text must be non-empty")
        spans = self._spans(raw_text, tuple(sorted(set(candidate_surfaces))))
        traces = []
        for center in spans:
            for left in (x for x in spans if x.end <= center.start):
                for right in (x for x in spans if x.start >= center.end):
                    traces.append(OrderedFrameTrace(
                        observation_id, left, center, right,
                        raw_text[left.end:center.start],
                        raw_text[center.end:right.start],
                    ))
        matches = []
        for trace in traces:
            for frame in self._frames:
                if (trace.center.surface == frame["center_candidate"]
                        and trace.left_gap == frame["left_gap"]
                        and trace.right_gap == frame["right_gap"]):
                    matches.append({
                        "frame_id": frame["frame_id"],
                        "trace": trace.to_dict(),
                        "status": "STRUCTURAL_PATTERN_MATCH",
                        "role_interpretation": "NOT_ASSIGNED",
                    })
        return {
            "observation_id": observation_id,
            "raw_text": raw_text,
            "candidate_trace_count": len(traces),
            "matching_frames": matches,
            "unmatched_trace_count": len(traces) - len(matches),
        }

    def frames(self) -> tuple[dict, ...]:
        if not self._fitted:
            raise ValueError("fit must be called before frames")
        return self._frames
