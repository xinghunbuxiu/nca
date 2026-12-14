"""Exact closest-point geometry for a segment and a circular obstacle."""
from dataclasses import dataclass
from math import hypot, isfinite


@dataclass(frozen=True)
class SegmentCircleClearance:
    interpolation: float
    closest_point: tuple[float, float]
    distance: float
    clearance: float


def segment_circle_clearance(
    start: tuple[float, float],
    end: tuple[float, float],
    center: tuple[float, float],
    radius: float,
) -> SegmentCircleClearance:
    """Return exact Euclidean segment-to-center distance and circle clearance.

    The segment is parameterized as start + t * (end - start), t in [0, 1].
    A zero-length segment is treated as a point (t=0).
    """
    if any(len(point) != 2 for point in (start, end, center)):
        raise ValueError("start, end and center must be two-dimensional")
    ax, ay = map(float, start)
    bx, by = map(float, end)
    cx, cy = map(float, center)
    r = float(radius)
    if any(not isfinite(value) for value in (ax, ay, bx, by, cx, cy, r)):
        raise ValueError("coordinates and radius must be finite")
    if r <= 0.0:
        raise ValueError("radius must be > 0")

    dx, dy = bx - ax, by - ay
    length_squared = dx * dx + dy * dy
    if length_squared == 0.0:
        t = 0.0
    else:
        t = max(0.0, min(1.0, ((cx - ax) * dx + (cy - ay) * dy) / length_squared))
    closest = (ax + t * dx, ay + t * dy)
    distance = hypot(cx - closest[0], cy - closest[1])
    return SegmentCircleClearance(t, closest, distance, distance - r)
