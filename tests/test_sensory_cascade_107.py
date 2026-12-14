import unittest

from nca.mechanical_stimulus_events import MechanicalStimulusEventDetector
from nca.receptor_adaptation import (
    AdaptationMode,
    AdaptationParameters,
    AdaptiveMechanoreceptor,
)
from nca.tissue_mechanics import SurfaceTissueMechanics, TissueMechanicalParameters


def receptor(mode):
    return AdaptiveMechanoreceptor(AdaptationParameters(
        mode=mode,
        adaptation_rate=0.3,
        adaptation_depth=0.8,
    ))


class SensoryCascade107Tests(unittest.TestCase):
    def test_unit_response_rate_makes_tissue_stage_identity(self):
        raw = receptor(AdaptationMode.SUSTAINED)
        cascaded = receptor(AdaptationMode.SUSTAINED)
        tissue = SurfaceTissueMechanics(
            TissueMechanicalParameters(sectors=2, response_rate=1.0)
        )
        sequence = (0.0, 0.6, 0.6, 0.2, 0.0)
        for external in sequence:
            internal = tissue.update((external, 0.0)).internal_sector_strains[0]
            self.assertAlmostEqual(internal, external)
            self.assertAlmostEqual(
                cascaded.step(internal).signal,
                raw.step(external).signal,
            )

    def test_filtered_step_creates_multiple_internal_transitions(self):
        tissue = SurfaceTissueMechanics(
            TissueMechanicalParameters(sectors=2, response_rate=0.5)
        )
        external_detector = MechanicalStimulusEventDetector(
            source_namespace="external", sectors=2
        )
        internal_detector = MechanicalStimulusEventDetector(
            source_namespace="internal", sectors=2
        )
        external_events = []
        internal_events = []
        for external in (0.0, 0.8, 0.8, 0.8, 0.8):
            external_frame = (external, 0.0)
            internal = tissue.update(external_frame).internal_sector_strains
            external_events.extend(external_detector.observe(external_frame))
            internal_events.extend(internal_detector.observe(internal))

        self.assertEqual([event.kind for event in external_events], ["onset"])
        self.assertGreater(len(internal_events), len(external_events))
        self.assertEqual(internal_events[0].kind, "onset")
        self.assertTrue(all(event.kind == "change" for event in internal_events[1:]))

    def test_external_release_is_immediate_but_internal_recovery_is_gradual(self):
        tissue = SurfaceTissueMechanics(
            TissueMechanicalParameters(sectors=2, response_rate=0.5)
        )
        external_detector = MechanicalStimulusEventDetector(
            source_namespace="external", sectors=2
        )
        internal_detector = MechanicalStimulusEventDetector(
            source_namespace="internal", sectors=2
        )
        for external in ((0.8, 0.0), (0.8, 0.0)):
            internal = tissue.update(external).internal_sector_strains
            external_detector.observe(external)
            internal_detector.observe(internal)

        external_release = external_detector.observe((0.0, 0.0))
        internal_after_release = tissue.update((0.0, 0.0)).internal_sector_strains
        internal_events = internal_detector.observe(internal_after_release)

        self.assertEqual([event.kind for event in external_release], ["release"])
        self.assertGreater(internal_after_release[0], 0.0)
        self.assertTrue(internal_events)
        self.assertEqual(internal_events[0].kind, "change")
        self.assertNotEqual(internal_events[0].kind, "release")

    def test_tissue_filtering_changes_change_sensitive_receptor_trace(self):
        raw = receptor(AdaptationMode.CHANGE_SENSITIVE)
        cascaded = receptor(AdaptationMode.CHANGE_SENSITIVE)
        tissue = SurfaceTissueMechanics(
            TissueMechanicalParameters(sectors=2, response_rate=0.5)
        )
        sequence = (0.0, 0.8, 0.8, 0.8, 0.0, 0.0)
        raw_trace = []
        cascade_trace = []
        for external in sequence:
            internal = tissue.update((external, 0.0)).internal_sector_strains[0]
            raw_trace.append(raw.step(external).signal)
            cascade_trace.append(cascaded.step(internal).signal)

        self.assertNotEqual(raw_trace, cascade_trace)
        self.assertEqual(raw_trace, [0.0, 0.8, 0.0, 0.0, 0.8, 0.0])
        self.assertEqual(cascade_trace[1], 0.4)
        self.assertGreater(cascade_trace[2], 0.0)
        self.assertGreater(cascade_trace[4], 0.0)

    def test_sector_count_mismatch_is_not_silently_compatible(self):
        tissue = SurfaceTissueMechanics(
            TissueMechanicalParameters(sectors=4, response_rate=0.5)
        )
        with self.assertRaises(ValueError):
            tissue.update((0.2, 0.0))


if __name__ == "__main__":
    unittest.main()
