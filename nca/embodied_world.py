"""A tiny deterministic body/world loop with a perception-only boundary.

World state is private to the simulator. The individual receives sensory
signatures and perceived positions, never entity IDs or physical parameters.
This is an experimental 2-D contact model, not realistic human physics.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import hypot
from typing import Iterable

from nca.active_exploration import MotorCommand


@dataclass(frozen=True)
class PhysicalObject:
    """Simulator-only object properties; never included in sensory output."""
    object_id: str
    position: tuple[float, float]
    radius: float
    resistance: float
    surface_response: float

    def __post_init__(self) -> None:
        if not self.object_id:
            raise ValueError("object_id must be non-empty")
        if len(self.position) != 2 or self.radius <= 0:
            raise ValueError("invalid object geometry")
        if self.resistance < 0 or not 0 <= self.surface_response <= 1:
            raise ValueError("invalid physical properties")


@dataclass
class Body:
    position: tuple[float, float] = (0.0, 0.0)
    radius: float = 0.25
    max_movement: float = 1.0
    max_contact: float = 1.0

    def __post_init__(self) -> None:
        if len(self.position) != 2 or self.radius <= 0:
            raise ValueError("invalid body geometry")
        if self.max_movement <= 0 or self.max_contact < 0:
            raise ValueError("invalid body limits")


@dataclass(frozen=True)
class PerceivedObject:
    """Sensory output only; deliberately has no simulator entity identifier."""
    observation_id: str
    sequence: int
    features: tuple[str, ...]
    position: tuple[float, float]
    contact: bool
    mechanical_strain: float = 0.0
    body_surface_location: tuple[float, float] | None = None


@dataclass(frozen=True)
class WorldStep:
    sequence: int
    body_position: tuple[float, float]
    perceptions: tuple[PerceivedObject, ...]
    contact_count: int


class EmbodiedWorld:
    """Deterministic 2-D world; its object state is not exposed to the learner."""

    def __init__(
        self,
        objects: Iterable[PhysicalObject],
        *,
        vision_range: float = 5.0,
        contact_resolution: float = 0.1,
        max_perceptions_per_frame: int | None = None,
        position_resolution: float | None = None,
    ) -> None:
        items = tuple(objects)
        if len({item.object_id for item in items}) != len(items):
            raise ValueError("object IDs must be unique inside the simulator")
        if vision_range <= 0 or contact_resolution <= 0:
            raise ValueError("sensor and contact ranges must be positive")
        if max_perceptions_per_frame is not None and (
            not isinstance(max_perceptions_per_frame, int)
            or isinstance(max_perceptions_per_frame, bool)
            or max_perceptions_per_frame < 1
        ):
            raise ValueError("max_perceptions_per_frame must be a positive integer or None")
        if position_resolution is not None and position_resolution <= 0:
            raise ValueError("position_resolution must be positive or None")
        self.__objects = list(items)
        self.vision_range = vision_range
        self.contact_resolution = contact_resolution
        self.max_perceptions_per_frame = max_perceptions_per_frame
        self.position_resolution = position_resolution
        self._sequence = 0

    def execute(self, body: Body, command: MotorCommand) -> WorldStep:
        """Execute one motor command, then return the body's sensory frame."""
        if not isinstance(body, Body) or not isinstance(command, MotorCommand):
            raise TypeError("execute requires Body and MotorCommand")
        dx, dy = command.movement
        length = hypot(dx, dy)
        if length > body.max_movement and length:
            scale = body.max_movement / length
            dx, dy = dx * scale, dy * scale
        body.position = (body.position[0] + dx, body.position[1] + dy)
        force = min(float(command.contact), body.max_contact)
        contacts = 0
        contact_responses: dict[str, int] = {}
        contact_mechanics: dict[str, tuple[float, tuple[float, float]]] = {}

        # Contact is resolved against actual geometry and physical resistance.
        for index, item in enumerate(self.__objects):
            ox, oy = item.position
            bx, by = body.position
            vx, vy = ox - bx, oy - by
            separation = hypot(vx, vy)
            threshold = body.radius + item.radius
            if separation > threshold:
                continue
            contacts += 1
            contact_responses[item.object_id] = round(item.surface_response * force * 4)
            # Local geometric compression proxy. This is not a measured
            # biological strain value; it is derived only from overlap geometry.
            penetration = max(0.0, threshold - separation)
            strain = min(1.0, penetration / body.radius)
            if separation > 0:
                location = (-vx / separation, -vy / separation)
            else:
                location = (1.0, 0.0)
            contact_mechanics[item.object_id] = (strain, location)
            if force > item.resistance and separation > 0:
                displacement = min(
                    self.contact_resolution,
                    (force - item.resistance) * self.contact_resolution,
                )
                self.__objects[index] = PhysicalObject(
                    item.object_id,
                    (ox + vx / separation * displacement,
                     oy + vy / separation * displacement),
                    item.radius,
                    item.resistance,
                    item.surface_response,
                )

        self._sequence += 1
        visible: list[tuple[float, float, tuple[str, ...], bool]] = []
        bx, by = body.position
        for item in self.__objects:
            ox, oy = item.position
            distance = hypot(ox - bx, oy - by)
            if distance > self.vision_range:
                continue
            touching = distance <= body.radius + item.radius
            # Numeric sensory bins, not words or semantic object labels.
            visual_bin = round(item.surface_response * 4)
            distance_bin = round(distance / self.contact_resolution)
            features = [f"visual:{visual_bin}", f"distance:{distance_bin}"]
            if item.object_id in contact_responses:
                features.append(f"contact-response:{contact_responses[item.object_id]}")
            perceived_position = (ox, oy)
            if self.position_resolution is not None:
                resolution = self.position_resolution
                perceived_position = (
                    round(ox / resolution) * resolution,
                    round(oy / resolution) * resolution,
                )
            mechanics = contact_mechanics.get(item.object_id)
            strain, surface_location = mechanics if mechanics is not None else (0.0, None)
            visible.append((distance, perceived_position, tuple(features), touching, strain, surface_location))

        # Limited attention exposes only the nearest N detections. This is an
        # experimental capacity constraint, not a claim about human vision.
        visible.sort(key=lambda row: (row[0], row[1], row[2]))
        if self.max_perceptions_per_frame is not None:
            visible = visible[: self.max_perceptions_per_frame]
        perceptions = tuple(
            PerceivedObject(
                observation_id=f"perception-{self._sequence}-{index}",
                sequence=self._sequence,
                features=row[2],
                position=row[1],
                contact=row[3],
                mechanical_strain=row[4],
                body_surface_location=row[5],
            )
            for index, row in enumerate(visible)
        )
        return WorldStep(
            self._sequence, body.position, perceptions, contacts
        )
