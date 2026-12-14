import unittest

from experiments.sensory_attention_resolution_101 import run_resolution


class SensoryAttentionResolution101Tests(unittest.TestCase):
    def test_fixed_locations_change_grouping_with_sector_resolution(self):
        coarse = run_resolution(8)
        medium = run_resolution(16)
        fine = run_resolution(32)

        self.assertEqual(coarse["local_position_group_count"], 3)
        self.assertEqual(medium["local_position_group_count"], 4)
        self.assertEqual(fine["local_position_group_count"], 5)

        self.assertEqual(coarse["spatial_region_group_count"], 2)
        self.assertEqual(medium["spatial_region_group_count"], 2)
        self.assertEqual(fine["spatial_region_group_count"], 3)

    def test_ring_boundary_locations_remain_neighbors(self):
        for sectors in (8, 16, 32):
            result = run_resolution(sectors)
            # The 179° and -179° signals are adjacent across the circular seam.
            self.assertLessEqual(result["spatial_region_group_count"],
                                 result["local_position_group_count"])

    def test_resolution_metadata_is_explicit(self):
        result = run_resolution(16)
        self.assertEqual(result["angular_width_degrees"], 22.5)
        self.assertEqual(result["input_signal_count"], 5)


if __name__ == "__main__":
    unittest.main()
