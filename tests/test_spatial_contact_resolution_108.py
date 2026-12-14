import math
import unittest

from nca.active_exploration import MotorCommand
from nca.cellular_touch_adaptation import AdaptiveCellularTouchSensor
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject
from nca.receptor_adaptation import AdaptationMode
from nca.sensory_signal_bridge import touch_signals


def make_world(angles, *, position_resolution=None):
    radius = 0.6
    objects = tuple(
        PhysicalObject(
            f"private-{index}",
            (radius * math.cos(math.radians(angle)),
             radius * math.sin(math.radians(angle))),
            radius=0.2,
            resistance=1.0,
            surface_response=0.5,
        )
        for index, angle in enumerate(angles)
    )
    return EmbodiedWorld(
        objects,
        vision_range=3.0,
        position_resolution=position_resolution,
    )


class SpatialContactResolution108Tests(unittest.TestCase):
    def observe(self, angles, *, sectors=8, position_resolution=None):
        world = make_world(angles, position_resolution=position_resolution)
        step = world.execute(Body(radius=0.5), MotorCommand("probe", (0.0, 0.0), 0.8))
        sensor = AdaptiveCellularTouchSensor(sectors=sectors)
        frame = sensor.read(step.perceptions)
        return step, frame, touch_signals(frame, sectors=sectors)

    def test_world_preserves_distinct_continuous_surface_locations(self):
        step, frame, _ = self.observe((5.0, 15.0))
        locations = [item.body_surface_location for item in step.perceptions]
        self.assertEqual(len(locations), 2)
        self.assertNotEqual(locations[0], locations[1])
        self.assertEqual(len({item.position for item in step.perceptions}), 2)

    def test_two_contacts_in_same_sector_are_merged_by_maximum(self):
        step, frame, _ = self.observe((5.0, 15.0), sectors=8)
        self.assertEqual(len(step.perceptions), 2)
        active_sectors = [
            index for index, value in enumerate(frame.sector_strains)
            if value > 0.0
        ]
        self.assertEqual(active_sectors, [0])
        self.assertAlmostEqual(frame.sector_strains[0], max(
            item.mechanical_strain for item in step.perceptions
        ))

    def test_contacts_in_distinct_sectors_remain_separate(self):
        step, frame, _ = self.observe((5.0, 80.0), sectors=8)
        active_sectors = [
            index for index, value in enumerate(frame.sector_strains)
            if value > 0.0
        ]
        self.assertEqual(len(active_sectors), 2)

    def test_bridge_replaces_exact_contact_position_with_sector_midpoint(self):
        step, frame, signals = self.observe((5.0,), sectors=8)
        source = step.perceptions[0].body_surface_location
        active = [
            signal for signal in signals
            if signal.channel == AdaptationMode.CHANGE_SENSITIVE.value
            and signal.activation > 0.0
        ]
        self.assertEqual(len(active), 1)
        expected_angle = math.radians(22.5)
        expected = (math.cos(expected_angle), math.sin(expected_angle))
        self.assertNotAlmostEqual(source[0], expected[0], places=5)
        self.assertAlmostEqual(active[0].location[0], expected[0])
        self.assertAlmostEqual(active[0].location[1], expected[1])

    def test_small_motion_across_sector_boundary_causes_discrete_location_jump(self):
        _, first, first_signals = self.observe((44.0,), sectors=8)
        _, second, second_signals = self.observe((46.0,), sectors=8)
        self.assertNotEqual(first.sector_strains, second.sector_strains)
        first_active = next(
            item for item in first_signals
            if item.channel == AdaptationMode.CHANGE_SENSITIVE.value
            and item.activation > 0.0
        )
        second_active = next(
            item for item in second_signals
            if item.channel == AdaptationMode.CHANGE_SENSITIVE.value
            and item.activation > 0.0
        )
        self.assertGreater(
            math.dist(first_active.location, second_active.location), 0.5
        )

    def test_world_position_quantization_does_not_define_surface_resolution(self):
        raw, _, _ = self.observe((5.0,), position_resolution=None)
        quantized, _, _ = self.observe((5.0,), position_resolution=0.5)
        self.assertNotEqual(raw.perceptions[0].position, quantized.perceptions[0].position)
        self.assertEqual(
            raw.perceptions[0].body_surface_location,
            quantized.perceptions[0].body_surface_location,
        )


if __name__ == "__main__":
    unittest.main()
