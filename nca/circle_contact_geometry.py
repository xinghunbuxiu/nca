"""Experimental circle-boundary contact geometry.

The model computes the arc of a circular body's boundary covered by an
overlapping circular object. It does not model pressure distribution,
deformation, friction, or a biological contact receptor.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import acos, atan2, cos, hypot, isfinite, pi, sin


@dataclass(frozen=True)
class CircleSurfaceContactPatch:
    """A boundary arc expressed in the body's local circular material frame."""
    center_angle_local: float | None
    half_angle: float
    arc_length: float
    start_coordinate: float | None
    end_coordinate: float | None
    covers_entire_surface: bool
    boundary_endpoints_world: tuple[tuple[float, float], tuple[float, float]] | None


def circle_surface_contact_patch(
    *,
    body_center: tuple[float, float],
    body_radius: float,
    object_center: tuple[float, float],
    object_radius: float,
    body_rotation: float = 0.0,
) -> CircleSurfaceContactPatch | None:
    """Return the exact circular boundary intersection arc, or None.

    A surface point belongs to the patch when it lies inside/on the object
    circle. The center angle is transformed into body-local coordinates.
    For a fully covered circumference, the center angle is undefined and
    represented as None. For coincident centers, no arbitrary direction is
    fabricated.
    """
    values = (*body_center, *object_center, body_radius, object_radius, body_rotation)
    if any(not isfinite(float(value)) for value in values):
        raise ValueError("geometry values must be finite")
    radius = float(body_radius)
    other_radius = float(object_radius)
    rotation = float(body_rotation)
    if radius <= 0.0 or other_radius <= 0.0:
        raise ValueError("circle radii must be positive")
    if len(body_center) != 2 or len(object_center) != 2:
        raise ValueError("circle centers must be two-dimensional")

    dx = float(object_center[0]) - float(body_center[0])
    dy = float(object_center[1]) - float(body_center[1])
    distance = hypot(dx, dy)
    circumference = 2.0 * pi * radius

    if distance == 0.0:
        if other_radius < radius:
            return None
        return CircleSurfaceContactPatch(
            None, pi, circumference, None, None, True, None
        )

    threshold = (radius * radius + distance * distance - other_radius * other_radius) / (
        2.0 * radius * distance
    )
    if threshold > 1.0:
        return None
    if threshold <= -1.0:
        return CircleSurfaceContactPatch(
            None, pi, circumference, None, None, True, None
        )

    half_angle = acos(max(-1.0, min(1.0, threshold)))
    world_center_angle = atan2(dy, dx) % (2.0 * pi)
    local_center_angle = (world_center_angle - rotation) % (2.0 * pi)
    half_arc = radius * half_angle
    center_coordinate = radius * local_center_angle
    start_coordinate = (center_coordinate - half_arc) % circumference
    end_coordinate = (center_coordinate + half_arc) % circumference

    endpoint_angles = (world_center_angle - half_angle, world_center_angle + half_angle)
    endpoints = tuple(
        (
            float(body_center[0]) + radius * cos(angle),
            float(body_center[1]) + radius * sin(angle),
        )
        for angle in endpoint_angles
    )
    return CircleSurfaceContactPatch(
        local_center_angle,
        half_angle,
        2.0 * half_arc,
        start_coordinate,
        end_coordinate,
        False,
        (endpoints[0], endpoints[1]),
    )
