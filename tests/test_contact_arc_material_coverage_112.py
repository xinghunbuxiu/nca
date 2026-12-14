import math
import unittest

from nca.circle_contact_geometry import circle_surface_contact_patch
from nca.contact_arc_material_coverage import ContactArcInput, ContactArcMaterialField


class ContactArcMaterialCoverage112Tests(unittest.TestCase):
    def patch(self, angle=0.0, distance=0.6, body_radius=0.5, object_radius=0.2):
        return circle_surface_contact_patch(
            body_center=(0.0, 0.0), body_radius=body_radius,
            object_center=(distance * math.cos(angle), distance * math.sin(angle)),
            object_radius=object_radius,
        )

    def field(self, count=64, rate=0.5):
        return ContactArcMaterialField(radius=0.5, sample_count=count, response_rate=rate)

    def test_arc_coverage_is_spatial_and_fractional(self):
        frame = self.field().update((ContactArcInput("a", self.patch()),))
        self.assertGreater(sum(v > 0 for v in frame.union_coverage), 1)
        self.assertTrue(any(0.0 < v < 1.0 for v in frame.union_coverage))
        self.assertEqual(frame.overlap_count, tuple(int(v > 0) for v in frame.union_coverage))

    def test_narrow_and_wide_arcs_cover_different_material_support(self):
        narrow = self.field().update((ContactArcInput("n", self.patch(object_radius=0.08)),))
        wide = self.field().update((ContactArcInput("w", self.patch(object_radius=0.3)),))
        self.assertGreater(sum(narrow.union_coverage), 0.0)
        self.assertGreater(sum(wide.union_coverage), sum(narrow.union_coverage))

    def test_moving_arc_leaves_old_state_and_activates_new_location(self):
        field = self.field()
        first = field.update((ContactArcInput("moving", self.patch(angle=0.0)),))
        second = field.update((ContactArcInput("moving", self.patch(angle=math.pi)),))
        old_index = max(range(field.sample_count), key=lambda i: first.union_coverage[i])
        new_index = max(range(field.sample_count), key=lambda i: second.union_coverage[i])
        self.assertNotEqual(old_index, new_index)
        self.assertGreater(second.internal_state[old_index], 0.0)
        self.assertGreater(second.internal_state[new_index], 0.0)
        self.assertLess(second.internal_state[old_index], first.internal_state[old_index])

    def test_multiple_contacts_keep_source_and_do_not_sum_overlap(self):
        field = self.field()
        a, b = self.patch(angle=0.0), self.patch(angle=0.05)
        frame = field.update((ContactArcInput("left", a), ContactArcInput("right", b)))
        self.assertEqual({x.contact_id for x in frame.contacts}, {"left", "right"})
        self.assertTrue(any(v == 2 for v in frame.overlap_count))
        for i in range(field.sample_count):
            self.assertLessEqual(frame.union_coverage[i], 1.0)
            self.assertAlmostEqual(
                frame.union_coverage[i],
                max(x.sample_coverage[i] for x in frame.contacts),
            )

    def test_separate_arcs_do_not_create_false_overlap(self):
        frame = self.field().update((
            ContactArcInput("a", self.patch(angle=0.0)),
            ContactArcInput("b", self.patch(angle=math.pi)),
        ))
        self.assertEqual(max(frame.overlap_count), 1)

    def test_old_material_state_recovers_after_arc_disappears(self):
        field = self.field()
        loaded = field.update((ContactArcInput("a", self.patch()),))
        released = field.update(())
        self.assertTrue(any(v > 0.0 for v in loaded.internal_state))
        self.assertTrue(any(v > 0.0 for v in released.internal_state))
        self.assertLess(sum(released.internal_state), sum(loaded.internal_state))

    def test_resolution_changes_discretized_coverage_but_not_arc_geometry(self):
        patch = self.patch()
        coarse, fine = self.field(16), self.field(128)
        a = coarse.update((ContactArcInput("a", patch),))
        b = fine.update((ContactArcInput("a", patch),))
        self.assertAlmostEqual(sum(a.union_coverage) * coarse.sample_spacing,
                               patch.arc_length, delta=coarse.sample_spacing * 1.1)
        self.assertAlmostEqual(sum(b.union_coverage) * fine.sample_spacing,
                               patch.arc_length, delta=fine.sample_spacing * 1.1)
        self.assertNotEqual(len(a.union_coverage), len(b.union_coverage))

    def test_full_surface_patch_covers_all_cells(self):
        patch = self.patch(distance=0.1, object_radius=0.7)
        frame = self.field().update((ContactArcInput("all", patch),))
        self.assertEqual(frame.union_coverage, (1.0,) * 64)

    def test_duplicate_contact_ids_and_invalid_configuration_are_rejected(self):
        field = self.field()
        patch = self.patch()
        with self.assertRaises(ValueError):
            field.update((ContactArcInput("same", patch), ContactArcInput("same", patch)))
        with self.assertRaises(ValueError):
            ContactArcMaterialField(radius=1.0, sample_count=2)


if __name__ == "__main__":
    unittest.main()
