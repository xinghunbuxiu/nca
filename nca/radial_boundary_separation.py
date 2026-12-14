"""Whole-boundary exact separation report and one-cut suggestion."""
from dataclasses import dataclass
from math import cos, isfinite, pi, sin
from typing import Sequence

from nca.segment_circle_clearance import SegmentCircleClearance, segment_circle_clearance
from nca.segment_contact_cuts import SegmentContactCut, generate_segment_contact_cut


@dataclass(frozen=True)
class BoundarySegmentReport:
    segment_index: int
    start: tuple[float, float]
    end: tuple[float, float]
    clearance: SegmentCircleClearance


@dataclass(frozen=True)
class RadialBoundarySeparationReport:
    segments: tuple[BoundarySegmentReport, ...]
    minimum_clearance: float
    worst_segment_index: int | None
    penetrating_segment_indices: tuple[int, ...]
    suggested_cut: SegmentContactCut | None
    status: str


def analyze_radial_boundary(
    displacements: Sequence[float], *, body_center: tuple[float, float],
    body_radius: float, obstacle_center: tuple[float, float],
    obstacle_radius: float, safety_gap: float = 0.0,
) -> RadialBoundarySeparationReport:
    """Check every closed polygon edge and suggest a cut for the worst one.

    Vertices follow the same fixed-angle radial parameterization used by the
    existing cut generator. The returned cut is not a whole-edge certificate.
    """
    values = tuple(float(value) for value in displacements)
    count = len(values)
    if count < 3:
        raise ValueError("at least three radial samples are required")
    if len(body_center) != 2 or len(obstacle_center) != 2:
        raise ValueError("centers must be two-dimensional")
    cx, cy = map(float, body_center)
    ox, oy = map(float, obstacle_center)
    R, r, gap = float(body_radius), float(obstacle_radius), float(safety_gap)
    if any(not isfinite(v) for v in (*values, cx, cy, ox, oy, R, r, gap)):
        raise ValueError("geometry and displacements must be finite")
    if R <= 0.0 or r <= 0.0:
        raise ValueError("radii must be > 0")
    if gap < 0.0:
        raise ValueError("safety_gap must be >= 0")
    if any(1.0 + value <= 0.0 for value in values):
        raise ValueError("all radial scale factors (1 + displacement) must be > 0")

    vertices = []
    for index, displacement in enumerate(values):
        angle = 2.0 * pi * index / count
        radial = R * (1.0 + displacement)
        vertices.append((cx + radial * cos(angle), cy + radial * sin(angle)))

    segments = []
    for index in range(count):
        start, end = vertices[index], vertices[(index + 1) % count]
        clearance = segment_circle_clearance(start, end, (ox, oy), r + gap)
        segments.append(BoundarySegmentReport(index, start, end, clearance))

    worst = min(segments, key=lambda item: item.clearance.clearance)
    penetrating = tuple(
        item.segment_index for item in segments if item.clearance.clearance < 0.0
    )
    if not penetrating:
        return RadialBoundarySeparationReport(
            tuple(segments), worst.clearance.clearance, None, (), None, "no_penetration"
        )

    try:
        cut = generate_segment_contact_cut(
            values, segment_index=worst.segment_index,
            interpolation=worst.clearance.interpolation,
            body_center=(cx, cy), body_radius=R,
            obstacle_center=(ox, oy), obstacle_radius=r, safety_gap=gap,
        )
    except ValueError as error:
        if "normal is undefined" not in str(error):
            raise
        return RadialBoundarySeparationReport(
            tuple(segments), worst.clearance.clearance, worst.segment_index,
            penetrating, None, "undefined_cut_normal",
        )
    if cut is None:
        raise RuntimeError("penetrating worst segment unexpectedly produced no cut")
    return RadialBoundarySeparationReport(
        tuple(segments), worst.clearance.clearance, worst.segment_index,
        penetrating, cut, "cut_suggested",
    )
