"""Discover relational contrasts between recurring ordered construction frames.

This module reports observed reversals and gap substitutions. It deliberately
does not label them as negation, intensification, scope, or semantic roles:
those interpretations require independent evidence.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Mapping, Sequence


class FrameContrastLearner:
    def __init__(self, *, min_shared_centers: int = 1) -> None:
        if type(min_shared_centers) is not int or min_shared_centers < 1:
            raise ValueError("min_shared_centers must be a positive integer")
        self.min_shared_centers = min_shared_centers
        self._contrasts: tuple[dict, ...] = ()
        self._fitted = False

    def fit(self, frame_report: Mapping) -> dict:
        if not isinstance(frame_report, Mapping):
            raise ValueError("frame_report must be a mapping")
        frames = frame_report.get("frames")
        if not isinstance(frames, Sequence) or isinstance(frames, (str, bytes)):
            raise ValueError("frame_report.frames must be a sequence")
        normalized = []
        for frame in frames:
            if not isinstance(frame, Mapping):
                raise ValueError("each frame must be a mapping")
            center = frame.get("center_candidate")
            left_gap = frame.get("left_gap")
            right_gap = frame.get("right_gap")
            pairs = frame.get("ordered_outer_pairs")
            if not isinstance(center, str) or not isinstance(left_gap, str) or not isinstance(right_gap, str):
                raise ValueError("frame center and gaps must be strings")
            if not isinstance(pairs, Sequence) or isinstance(pairs, (str, bytes)):
                raise ValueError("ordered_outer_pairs must be a sequence")
            for pair in pairs:
                if not isinstance(pair, Sequence) or isinstance(pair, (str, bytes)) or len(pair) != 2:
                    raise ValueError("each outer pair must contain exactly two surfaces")
                if not all(isinstance(x, str) and x for x in pair):
                    raise ValueError("outer pair surfaces must be non-empty strings")
                normalized.append({
                    "center": center, "left_gap": left_gap, "right_gap": right_gap,
                    "left": pair[0], "right": pair[1],
                    "source_frame_id": frame.get("frame_id"),
                })

        # A directional reversal is only reported when both orders were
        # independently observed with the same center and exact gap signature.
        directional = defaultdict(set)
        for row in normalized:
            key = (row["center"], row["left_gap"], row["right_gap"])
            directional[key].add((row["left"], row["right"]))
        reversals = []
        for key, pairs in sorted(directional.items()):
            center, left_gap, right_gap = key
            for left, right in sorted(pairs):
                if left != right and (right, left) in pairs and left < right:
                    reversals.append({
                        "center_candidate": center,
                        "left_gap": left_gap,
                        "right_gap": right_gap,
                        "observed_orders": [[left, right], [right, left]],
                        "contrast_type": "ORDER_REVERSAL",
                        "evidence": "both ordered pairs independently occur in the frame report",
                        "semantic_interpretation": "UNRESOLVED",
                    })

        # Gap variants are grouped only if the same center and outer pair recur.
        variants = defaultdict(set)
        for row in normalized:
            variants[(row["center"], row["left"], row["right"])].add(
                (row["left_gap"], row["right_gap"])
            )
        gap_contrasts = []
        for (center, left, right), signatures in sorted(variants.items()):
            if len(signatures) < 2:
                continue
            ordered = sorted(signatures)
            gap_contrasts.append({
                "center_candidate": center,
                "ordered_outer_pair": [left, right],
                "gap_signatures": [
                    {"left_gap": x[0], "right_gap": x[1]} for x in ordered
                ],
                "contrast_type": "CONSTRUCTION_GAP_VARIATION",
                "evidence": "same ordered surface triple recurs with different intervening strings",
                "functional_interpretation": "UNRESOLVED",
                "scope_interpretation": "UNRESOLVED",
            })

        self._contrasts = tuple(reversals + gap_contrasts)
        self._fitted = True
        return {
            "source_frame_count": len(frames),
            "normalized_ordered_pair_count": len(normalized),
            "order_reversal_count": len(reversals),
            "gap_variation_count": len(gap_contrasts),
            "contrasts": list(self._contrasts),
            "gold_semantic_labels_used": False,
            "interpretation_boundary": [
                "order reversal is not proof of agent/patient role reversal",
                "gap variation is not proof of negation or degree scope",
                "functional meaning remains unresolved without independent grounding",
            ],
        }

    def contrasts(self) -> tuple[dict, ...]:
        if not self._fitted:
            raise ValueError("fit must be called before contrasts")
        return self._contrasts
