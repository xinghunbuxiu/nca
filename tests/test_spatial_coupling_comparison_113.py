import unittest
from nca.spatial_coupling_comparison import SpatialCouplingComparison

class SpatialCouplingComparison113Tests(unittest.TestCase):
    def test_zero_coupling_matches_independent_cells(self):
        m = SpatialCouplingComparison(sample_count=16, response_rate=0.4, diffusion_rate=0.0)
        for inputs in (((4, 1.0),), (), ((9, 0.5),), ()):
            f = m.update(inputs)
            self.assertEqual(f.local_states, f.coupled_states)

    def test_single_pulse_spreads_only_in_coupled_model(self):
        m = SpatialCouplingComparison(sample_count=16, response_rate=1.0, diffusion_rate=0.2)
        f = m.update(((0, 1.0),))
        self.assertEqual(sum(v > 0 for v in f.local_states), 1)
        self.assertGreater(sum(v > 0 for v in f.coupled_states), 1)
        self.assertGreater(f.coupled_states[1], 0.0)
        self.assertGreater(f.coupled_states[-1], 0.0)

    def test_diffusion_lowers_peak_and_conserves_sum(self):
        f = SpatialCouplingComparison(sample_count=16, response_rate=1.0, diffusion_rate=0.2).update(((5, 1.0),))
        self.assertLess(max(f.coupled_states), max(f.local_states))
        self.assertAlmostEqual(sum(f.coupled_states), sum(f.local_states), places=12)

    def test_zero_state_stays_zero_without_input(self):
        m = SpatialCouplingComparison(sample_count=12, diffusion_rate=0.25)
        for _ in range(5):
            f = m.update(())
            self.assertEqual(f.local_states, (0.0,) * 12)
            self.assertEqual(f.coupled_states, (0.0,) * 12)

    def test_uniform_field_is_unchanged_by_diffusion(self):
        m = SpatialCouplingComparison(sample_count=12, response_rate=1.0, diffusion_rate=0.3)
        m.update(tuple((i, 0.7) for i in range(12)))
        f = m.update(tuple((i, 0.7) for i in range(12)))
        self.assertTrue(all(abs(v - 0.7) < 1e-12 for v in f.coupled_states))

    def test_periodic_boundary_connects_last_and_first(self):
        f = SpatialCouplingComparison(sample_count=10, response_rate=1.0, diffusion_rate=0.25).update(((0, 1.0),))
        self.assertGreater(f.coupled_states[-1], 0.0)
        self.assertGreater(f.coupled_states[1], 0.0)

    def test_rotation_equivariance(self):
        a = SpatialCouplingComparison(sample_count=12, response_rate=1.0, diffusion_rate=0.2)
        b = SpatialCouplingComparison(sample_count=12, response_rate=1.0, diffusion_rate=0.2)
        x, y = a.update(((0, 1.0),)), b.update(((3, 1.0),))
        self.assertEqual(y.coupled_states, x.coupled_states[-3:] + x.coupled_states[:-3])

    def test_invalid_parameters_and_inputs_rejected(self):
        with self.assertRaises(ValueError): SpatialCouplingComparison(diffusion_rate=0.5001)
        with self.assertRaises(ValueError): SpatialCouplingComparison().update(((-1, 0.2),))
        with self.assertRaises(ValueError): SpatialCouplingComparison().update(((0, 1.1),))

if __name__ == "__main__": unittest.main()