"""Conservative linear cuts for one point on a piecewise-linear radial boundary.

A cut constrains one fixed interpolation point to a supporting half-space of
a circular obstacle. It is sufficient for clearance at that point only; it
does not certify the whole segment.
"""
from dataclasses import dataclass
from math import cos, hypot, isfinite, pi, sin
from typing import Sequence


@dataclass(frozen=True)
class SegmentContactCut:
    segment_index: int
    interpolation: float
    normal: tuple[float, float]
    coefficients: tuple[float, ...]
    lower_bound: float
    current_distance: float
    required_distance: float


def generate_segment_contact_cut(
    displacements: Sequence[float],
    *,
    segment_index: int,
    interpolation: float,
    body_center: tuple[float, float],
    body_radius: float,
    obstacle_center: tuple[float, float],
    obstacle_radius: float,
    safety_gap: float = 0.0,
    normal_epsilon: float = 1e-12,
) -> SegmentContactCut | None:
    """Generate A*u >= b for a currently penetrating segment interpolation.

    The boundary point is affine in the two adjacent radial displacements.
    Its current outward normal defines a supporting half-space:
        normal dot (point - obstacle_center) >= obstacle_radius + safety_gap.
    Any point satisfying this half-space is outside the obstacle disk with
    at least the requested radial clearance. The half-space is conservative
    and applies only to this one fixed interpolation parameter.
    """
    values = tuple(float(value) for value in displacements)
    count = len(values)
    if count < 3:
        raise ValueError("at least three displacement samples are required")
    if not isinstance(segment_index, int) or isinstance(segment_index, bool):
        raise ValueError("segment_index must be an integer")
    if not 0 <= segment_index < count:
        raise ValueError("segment_index is outside the boundary")
    t = float(interpolation)
    R, r = float(body_radius), float(obstacle_radius)
    gap, eps = float(safety_gap), float(normal_epsilon)
    if not isfinite(t) or not 0.0 <= t <= 1.0:
        raise ValueError("interpolation must be finite and in [0, 1]")
    if not isfinite(R) or R <= 0.0 or not isfinite(r) or r <= 0.0:
        raise ValueError("radii must be finite and > 0")
    if not isfinite(gap) or gap < 0.0:
        raise ValueError("safety_gap must be finite and >= 0")
    if not isfinite(eps) or eps <= 0.0:
        raise ValueError("normal_epsilon must be finite and > 0")
    if len(body_center) != 2 or len(obstacle_center) != 2:
        raise ValueError("centers must be two-dimensional")
    cx, cy = map(float, body_center)
    ox, oy = map(float, obstacle_center)
    if any(not isfinite(v) for v in (*values, cx, cy, ox, oy)):
        raise ValueError("geometry and displacement values must be finite")

    next_index = (segment_index + 1) % count
    angle_a = 2.0 * pi * segment_index / count
    angle_b = 2.0 * pi * next_index / count
    na = (cos(angle_a), sin(angle_a))
    nb = (cos(angle_b), sin(angle_b))
    radial_a = 1.0 + values[segment_index]
    radial_b = 1.0 + values[next_index]
    point = (
        cx + R * ((1.0 - t) * radial_a * na[0] + t * radial_b * nb[0]),
        cy + R * ((1.0 - t) * radial_a * na[1] + t * radial_b * nb[1]),
    )
    vx, vy = point[0] - ox, point[1] - oy
    distance = hypot(vx, vy)
    required = r + gap
    if distance >= required:
        return None
    if distance <= eps:
        raise ValueError("outward normal is undefined at the obstacle center")
    normal = (vx / distance, vy / distance)

    coefficients = [0.0] * count
    coefficients[segment_index] += R * (1.0 - t) * (
        normal[0] * na[0] + normal[1] * na[1]
    )
    coefficients[next_index] += R * t * (
        normal[0] * nb[0] + normal[1] * nb[1]
    )
    base_projection = (
        normal[0] * (cx - ox) + normal[1] * (cy - oy)
        + R * ((1.0 - t) * (normal[0] * na[0] + normal[1] * na[1])
               + t * (normal[0] * nb[0] + normal[1] * nb[1]))
    )
    return SegmentContactCut(
        segment_index, t, normal, tuple(coefficients),
        required - base_projection, distance, required,
    )
