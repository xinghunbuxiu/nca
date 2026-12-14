"""Sample geometric overlap depth along a circular body's boundary.

The returned values are geometric interference depths for two rigid circles.
They are not pressure, strain, deformation, force, or biological signals.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import cos, hypot, isfinite, pi, sin


@dataclass(frozen=True)
class CircleBoundaryOverlapProfile:
    """Boundary samples in the body's local material-coordinate frame."""
    sample_angles_local: tuple[float, ...]
    material_coordinates: tuple[float, ...]
    boundary_points_world: tuple[tuple[float, float], ...]
    overlap_depths: tuple[float, ...]
    contact_samples: tuple[bool, ...]
    maximum_overlap_depth: float
    contact_sample_count: int


def sample_circle_boundary_overlap(
    *,
    body_center: tuple[float, float],
    body_radius: float,
    object_center: tuple[float, float],
    object_radius: float,
    sample_count: int = 128,
    body_rotation: float = 0.0,
) -> CircleBoundaryOverlapProfile:
    """Sample object-circle intrusion depth at evenly spaced body-boundary points.

    For each body-boundary point P, depth = max(0, object_radius - |P-O|).
    This is a rigid-geometry overlap measure only. It does not estimate a
    compliant body's actual deformation or contact pressure.
    """
    if len(body_center) != 2 or len(object_center) != 2:
        raise ValueError("circle centers must be two-dimensional")
    if not isinstance(sample_count, int) or isinstance(sample_count, bool) or sample_count < 3:
        raise ValueError("sample_count must be an integer >= 3")
    values = (*body_center, *object_center, body_radius, object_radius, body_rotation)
    if any(not isfinite(float(value)) for value in values):
        raise ValueError("geometry values must be finite")
    radius = float(body_radius)
    other_radius = float(object_radius)
    rotation = float(body_rotation)
    if radius <= 0.0 or other_radius <= 0.0:
        raise ValueError("circle radii must be positive")

    angles = tuple(2.0 * pi * index / sample_count for index in range(sample_count))
    coordinates = tuple(radius * angle for angle in angles)
    points = []
    depths = []
    for local_angle in angles:
        world_angle = local_angle + rotation
        point = (
            float(body_center[0]) + radius * cos(world_angle),
            float(body_center[1]) + radius * sin(world_angle),
        )
        points.append(point)
        distance = hypot(point[0] - float(object_center[0]),
                         point[1] - float(object_center[1]))
        depths.append(max(0.0, other_radius - distance))

    depth_tuple = tuple(depths)
    contacts = tuple(depth > 0.0 for depth in depth_tuple)
    return CircleBoundaryOverlapProfile(
        angles,
        coordinates,
        tuple(points),
        depth_tuple,
        contacts,
        max(depth_tuple, default=0.0),
        sum(contacts),
    )
