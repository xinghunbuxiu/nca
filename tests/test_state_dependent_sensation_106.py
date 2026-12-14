import unittest

from nca.receptor_adaptation import (
    AdaptationMode,
    AdaptationParameters,
    AdaptiveMechanoreceptor,
)
from nca.tissue_mechanics import SurfaceTissueMechanics, TissueMechanicalParameters


class StateDependentSensation106Tests(unittest.TestCase):
    def tissue(self):
        return SurfaceTissueMechanics(
            TissueMechanicalParameters(sectors=2, response_rate=0.5)
        )

    def receptor(self):
        return AdaptiveMechanoreceptor(AdaptationParameters(
            mode=AdaptationMode.SUSTAINED,
            adaptation_rate=0.3,
            adaptation_depth=0.8,
        ))

    def test_same_external_load_can_produce_different_internal_tissue_state(self):
        fresh = self.tissue()
        history = self.tissue()
        for _ in range(4):
            history.update((0.8, 0.0))
        for _ in range(2):
            history.update((0.0, 0.0))

        fresh_frame = fresh.update((0.6, 0.0))
        history_frame = history.update((0.6, 0.0))

        self.assertEqual(fresh_frame.external_sector_strains, (0.6, 0.0))
        self.assertEqual(history_frame.external_sector_strains, (0.6, 0.0))
        self.assertNotEqual(
            fresh_frame.internal_sector_strains[0],
            history_frame.internal_sector_strains[0],
        )

    def test_same_receptor_input_depends_on_adaptation_history(self):
        fresh = self.receptor()
        adapted = self.receptor()
        for _ in range(5):
            adapted.step(0.6)

        fresh_response = fresh.step(0.6)
        adapted_response = adapted.step(0.6)

        self.assertEqual(fresh_response.input_strain, adapted_response.input_strain)
        self.assertLess(adapted_response.signal, fresh_response.signal)
        self.assertGreater(adapted_response.adaptation_state, 0.0)

    def test_recovery_interval_changes_response_to_same_repeated_input(self):
        immediate = self.receptor()
        recovered = self.receptor()
        for receptor in (immediate, recovered):
            for _ in range(5):
                receptor.step(0.6)

        immediate.step(0.0)
        for _ in range(5):
            recovered.step(0.0)

        immediate_response = immediate.step(0.6)
        recovered_response = recovered.step(0.6)

        self.assertEqual(immediate_response.input_strain, recovered_response.input_strain)
        self.assertGreater(recovered_response.signal, immediate_response.signal)
        self.assertLess(
            recovered_response.adaptation_state,
            immediate_response.adaptation_state,
        )

    def test_tissue_history_changes_downstream_response_with_fresh_receptors(self):
        fresh_tissue = self.tissue()
        loaded_tissue = self.tissue()
        for _ in range(4):
            loaded_tissue.update((0.8, 0.0))
        for _ in range(2):
            loaded_tissue.update((0.0, 0.0))

        fresh_internal = fresh_tissue.update((0.6, 0.0)).internal_sector_strains[0]
        history_internal = loaded_tissue.update((0.6, 0.0)).internal_sector_strains[0]

        fresh_response = self.receptor().step(fresh_internal)
        history_response = self.receptor().step(history_internal)

        self.assertNotEqual(fresh_internal, history_internal)
        self.assertNotEqual(fresh_response.signal, history_response.signal)


if __name__ == "__main__":
    unittest.main()
