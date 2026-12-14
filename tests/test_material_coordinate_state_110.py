import math
import unittest
from nca.material_coordinate_state import CircularMaterialCoordinate, MaterialCoordinateStateField

class MaterialCoordinateState110Tests(unittest.TestCase):
    def make_field(self, sample_count=32):
        return MaterialCoordinateStateField(radius=1.0, sample_count=sample_count, response_rate=0.5)

    def test_same_material_coordinate_retains_history_across_frames(self):
        field = self.make_field()
        first = field.update(((0.0, 0.8),))
        second = field.update(((0.0, 0.0),))
        self.assertGreater(first.internal_states[0], 0.0)
        self.assertGreater(second.internal_states[0], 0.0)
        self.assertLess(second.internal_states[0], first.internal_states[0])

    def test_separated_positions_have_separate_state_support(self):
        field = self.make_field()
        circumference = field.coordinate.circumference
        frame = field.update(((0.0, 1.0), (circumference / 2.0, 0.7)))
        self.assertGreater(frame.internal_states[0], 0.0)
        self.assertGreater(frame.internal_states[field.sample_count // 2], 0.0)
        self.assertEqual(frame.internal_states[field.sample_count // 4], 0.0)

    def test_moving_load_leaves_old_state_and_establishes_new_state(self):
        field = self.make_field()
        circumference = field.coordinate.circumference
        for _ in range(4):
            field.update(((0.0, 0.8),))
        moved = field.update(((circumference / 2.0, 0.6),))
        self.assertGreater(moved.internal_states[0], 0.0)
        self.assertGreater(moved.internal_states[field.sample_count // 2], 0.0)
        self.assertLess(moved.internal_states[0], 0.8)

    def test_body_local_coordinate_is_rigid_transform_invariant(self):
        mapper = CircularMaterialCoordinate(radius=0.25)
        angle, rotation, center = 0.7, 1.2, (4.0, -3.0)
        local = (math.cos(angle), math.sin(angle))
        c, s = math.cos(rotation), math.sin(rotation)
        world = (c * local[0] - s * local[1], s * local[0] + c * local[1])
        point = (center[0] + world[0], center[1] + world[1])
        self.assertAlmostEqual(mapper.from_direction(local),
            mapper.from_world_points(center, point, body_rotation=rotation), places=12)

    def test_periodic_coordinate_wraps(self):
        field = self.make_field()
        circumference = field.coordinate.circumference
        a = field.update(((0.1, 0.9),))
        b = field.update(((0.1 + circumference, 0.9),))
        for left, right in zip(a.external_loads, b.external_loads):
            self.assertAlmostEqual(left, right, places=12)

    def test_resolution_is_explicit(self):
        coarse, fine = self.make_field(16), self.make_field(64)
        self.assertAlmostEqual(coarse.sample_spacing, 2.0 * math.pi / 16)
        self.assertAlmostEqual(fine.sample_spacing, 2.0 * math.pi / 64)
        self.assertLess(fine.sample_spacing, coarse.sample_spacing)

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            MaterialCoordinateStateField(radius=1.0, sample_count=2)
        with self.assertRaises(ValueError):
            self.make_field().update(((float("nan"), 0.2),))
        with self.assertRaises(ValueError):
            self.make_field().update(((0.0, 1.2),))

if __name__ == "__main__":
    unittest.main()
