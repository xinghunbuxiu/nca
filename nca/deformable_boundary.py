"""Static radial deformation of a circular boundary under a rigid circular obstacle.

This is a dimensionless discrete boundary model, not a biological tissue model.
"""
from dataclasses import dataclass
from math import cos, hypot, isfinite, pi, sin, sqrt
from typing import Sequence


@dataclass(frozen=True)
class BoundarySolveResult:
    status: str
    displacements: tuple[float, ...]
    contact_multipliers: tuple[float, ...]
    lower_bound_multipliers: tuple[float, ...]
    contact_gaps: tuple[float, ...]
    boundary_points: tuple[tuple[float, float], ...]
    energy: float
    iterations: int
    kkt_residual: float
    minimum_segment_clearance: float | None
    message: str


def evaluate_boundary_energy(
    displacements: Sequence[float], *, radial_stiffness: float, neighbor_stiffness: float
) -> tuple[float, tuple[float, ...]]:
    """Return the mesh-scaled energy and its analytic gradient."""
    values = tuple(float(v) for v in displacements)
    n = len(values)
    if n < 3:
        raise ValueError("at least three displacement samples are required")
    kr, kt = float(radial_stiffness), float(neighbor_stiffness)
    if not isfinite(kr) or kr <= 0.0:
        raise ValueError("radial_stiffness must be finite and > 0")
    if not isfinite(kt) or kt < 0.0:
        raise ValueError("neighbor_stiffness must be finite and >= 0")
    if any(not isfinite(v) for v in values):
        raise ValueError("displacements must be finite")
    step = 2.0 * pi / n
    energy = 0.5 * kr * step * sum(v * v for v in values)
    energy += 0.5 * kt / step * sum(
        (values[(i + 1) % n] - values[i]) ** 2 for i in range(n)
    )
    gradient = tuple(
        kr * step * values[i]
        + kt / step * (2.0 * values[i] - values[(i - 1) % n] - values[(i + 1) % n])
        for i in range(n)
    )
    return energy, gradient


def _distance_to_segment(
    point: tuple[float, float],
    start: tuple[float, float],
    end: tuple[float, float],
) -> float:
    px, py = point
    ax, ay = start
    bx, by = end
    dx, dy = bx - ax, by - ay
    length_sq = dx * dx + dy * dy
    if length_sq == 0.0:
        return hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length_sq))
    return hypot(px - (ax + t * dx), py - (ay + t * dy))


def solve_radial_boundary_contact(
    *,
    sample_count: int,
    body_center: tuple[float, float] = (0.0, 0.0),
    body_radius: float = 1.0,
    obstacle_center: tuple[float, float],
    obstacle_radius: float,
    radial_stiffness: float,
    neighbor_stiffness: float,
    safety_margin: float = 1e-6,
    tolerance: float = 1e-10,
    max_iterations: int = 200000,
) -> BoundarySolveResult:
    """Solve the convex bound-constrained energy problem by cyclic coordinate minimization.

    Contact bounds use the near-side ray/circle intersection branch. The returned
    multipliers belong to this dimensionless optimization problem only.
    """
    if not isinstance(sample_count, int) or isinstance(sample_count, bool) or sample_count < 3:
        raise ValueError("sample_count must be an integer >= 3")
    if not isinstance(max_iterations, int) or isinstance(max_iterations, bool) or max_iterations < 1:
        raise ValueError("max_iterations must be an integer >= 1")
    R, r = float(body_radius), float(obstacle_radius)
    kr, kt = float(radial_stiffness), float(neighbor_stiffness)
    margin, tol = float(safety_margin), float(tolerance)
    if not isfinite(R) or R <= 0.0 or not isfinite(r) or r <= 0.0:
        raise ValueError("radii must be finite and > 0")
    if not isfinite(kr) or kr <= 0.0 or not isfinite(kt) or kt < 0.0:
        raise ValueError("stiffnesses must be finite; radial > 0 and neighbor >= 0")
    if not isfinite(margin) or not 0.0 < margin < 1.0:
        raise ValueError("safety_margin must be finite and in (0, 1)")
    if not isfinite(tol) or tol <= 0.0:
        raise ValueError("tolerance must be finite and > 0")
    if len(body_center) != 2 or len(obstacle_center) != 2:
        raise ValueError("centers must be two-dimensional")
    cx, cy = map(float, body_center)
    ox, oy = map(float, obstacle_center)
    if any(not isfinite(v) for v in (cx, cy, ox, oy)):
        raise ValueError("center coordinates must be finite")

    qx, qy = ox - cx, oy - cy
    d = hypot(qx, qy)
    lower = -1.0 + margin
    empty = (0.0,) * sample_count
    if d <= r or d + r <= R or d + R <= r:
        return BoundarySolveResult(
            "unsupported_topology", empty, empty, empty, empty, (), 0.0, 0, 0.0, None,
            "Only external circle contact without containment is supported.",
        )

    step = 2.0 * pi / sample_count
    upper: list[float] = []
    for i in range(sample_count):
        angle = i * step
        nx, ny = cos(angle), sin(angle)
        projection = qx * nx + qy * ny
        discriminant = r * r - (d * d - projection * projection)
        scale = max(1.0, r * r, d * d)
        if discriminant < -tol * scale:
            upper.append(float("inf"))
            continue
        root = projection - sqrt(max(0.0, discriminant))
        if root <= 0.0:
            upper.append(float("inf"))
            continue
        upper.append(root / R - 1.0)

    if any(bound < lower for bound in upper):
        return BoundarySolveResult(
            "infeasible", empty, empty, empty, empty, (), 0.0, 0, 0.0, None,
            "A near-side contact bound conflicts with the positive-radius safety bound.",
        )
    if any(isfinite(bound) and bound - lower <= tol for bound in upper):
        return BoundarySolveResult(
            "degenerate_bounds", empty, empty, empty, empty, (), 0.0, 0, 0.0, None,
            "A contact upper bound coincides numerically with the radial lower bound.",
        )

    # Feasible initial point: the undeformed circle, moved inward only where required.
    u = [max(lower, min(0.0, bound)) for bound in upper]
    diagonal = kr * step + 2.0 * kt / step
    neighbor_factor = kt / step
    converged = False
    iterations = 0
    for iterations in range(1, max_iterations + 1):
        max_change = 0.0
        for i in range(sample_count):
            target = neighbor_factor * (u[(i - 1) % sample_count] + u[(i + 1) % sample_count]) / diagonal
            updated = max(lower, min(upper[i], target))
            max_change = max(max_change, abs(updated - u[i]))
            u[i] = updated
        if max_change <= tol * max(1.0, max(abs(v) for v in u)):
            converged = True
            break

    energy, gradient = evaluate_boundary_energy(
        u, radial_stiffness=kr, neighbor_stiffness=kt
    )
    contact_multipliers = []
    lower_multipliers = []
    kkt_residual = 0.0
    gaps = []
    for i, value in enumerate(u):
        upper_active = isfinite(upper[i]) and upper[i] - value <= tol * 20.0
        lower_active = value - lower <= tol * 20.0
        if upper_active and lower_active:
            residual = abs(gradient[i])
            lam = mu = 0.0
        elif upper_active:
            residual = max(0.0, gradient[i])
            lam, mu = max(0.0, -gradient[i]), 0.0
        elif lower_active:
            residual = max(0.0, -gradient[i])
            lam, mu = 0.0, max(0.0, gradient[i])
        else:
            residual = abs(gradient[i])
            lam = mu = 0.0
        kkt_residual = max(kkt_residual, residual)
        contact_multipliers.append(lam)
        lower_multipliers.append(mu)
        gaps.append(upper[i] - value if isfinite(upper[i]) else float("inf"))

    points = tuple(
        (cx + R * (1.0 + u[i]) * cos(i * step),
         cy + R * (1.0 + u[i]) * sin(i * step))
        for i in range(sample_count)
    )
    clearance = min(
        _distance_to_segment((ox, oy), points[i], points[(i + 1) % sample_count]) - r
        for i in range(sample_count)
    )
    geom_tol = tol * max(1.0, R, r, d)
    if not converged:
        status = "not_converged"
        message = "Coordinate minimization reached max_iterations before tolerance."
    elif clearance < -geom_tol:
        status = "segment_penetration"
        message = "A piecewise-linear boundary segment intersects the obstacle."
    else:
        status = "solved"
        message = "Discrete KKT conditions and piecewise-linear segment clearance passed."
    return BoundarySolveResult(
        status, tuple(u), tuple(contact_multipliers), tuple(lower_multipliers),
        tuple(gaps), points, energy, iterations, kkt_residual, clearance, message,
    )
