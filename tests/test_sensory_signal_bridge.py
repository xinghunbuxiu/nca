import unittest

from nca.body_signal_integration import BodySignalIntegrator
from nca.cellular_touch_adaptation import AdaptiveCellularTouchSensor
from nca.embodied_world import PerceivedObject
from nca.thermal_afferents import ThermalPolarity, ThermalSite
from nca.thermal_signal_integration import RegionalThermalInput, ThermalSignalIntegrator
from nca.sensory_signal_bridge import touch_signals, thermal_signals
from nca.cognitive_session import CognitiveInteractionSession
from nca.episode_memory import EpisodeEventType


class SensorySignalBridgeTests(unittest.TestCase):
    def test_touch_transduction_keeps_channels_and_spatial_location(self):
        sensor = AdaptiveCellularTouchSensor(sectors=8)
        perception = PerceivedObject(
            observation_id="touch-1", sequence=0, features=(), position=(0.0, 0.0),
            contact=True, mechanical_strain=0.8, body_surface_location=(1.0, 0.0),
        )
        frame = sensor.read((perception,))
        signals = touch_signals(frame, sectors=8)
        active = [item for item in signals if item.activation > 0]
        self.assertEqual({item.modality for item in active}, {"mechanical_receptor"})
        self.assertEqual({item.channel for item in active}, {"change_sensitive", "sustained"})
        self.assertTrue(all(item.location[0] > 0 for item in active))

    def test_thermal_transduction_keeps_sites_channels_and_coordinates(self):
        frame = ThermalSignalIntegrator().integrate([
            RegionalThermalInput("skin-left", -1.0, 0.0, ThermalSite.SKIN,
                                 ThermalPolarity.WARM_SENSITIVE, 0.6),
            RegionalThermalInput("core", 0.0, 1.0, ThermalSite.CORE,
                                 ThermalPolarity.COOL_SENSITIVE, 0.3),
        ])
        signals = thermal_signals(frame)
        self.assertEqual(len(signals), 8)  # two locations × four retained channels
        active = [item for item in signals if item.activation > 0.0]
        self.assertEqual(len(active), 2)
        self.assertEqual({item.modality for item in active}, {"thermal_afferent"})
        self.assertEqual({item.channel for item in active},
                         {"skin:warm_sensitive", "core:cool_sensitive"})
        self.assertEqual({item.location for item in active}, {(-1.0, 0.0), (0.0, 1.0)})

    def test_session_records_raw_signals_without_claim_measurements(self):
        frame = ThermalSignalIntegrator().integrate([
            RegionalThermalInput("skin", 1.0, 0.0, ThermalSite.SKIN,
                                 ThermalPolarity.WARM_SENSITIVE, 0.7),
        ])
        session = CognitiveInteractionSession()
        event = session.record_sensory_signals(frame_id="thermal-0", signals=thermal_signals(frame))
        self.assertEqual(event.event_type, EpisodeEventType.SENSORY_SIGNAL)
        self.assertEqual(event.source.value, "SELF_PERCEPTION")
        self.assertEqual(event.payload["semantic_interpretation"], None)
        self.assertEqual(event.payload["proposition_measurements"], [])
        self.assertEqual(len(session.ledger.evidence_origin_ids(event.event_id)), 1)

    def test_session_rejects_mixed_ticks_and_duplicate_channels(self):
        from nca.sensory_signal_bridge import SensorySignalObservation
        session = CognitiveInteractionSession()
        a = SensorySignalObservation(0, "touch", "fast", (1.0, 0.0), 0.5)
        b = SensorySignalObservation(1, "touch", "slow", (1.0, 0.0), 0.4)
        with self.assertRaises(ValueError):
            session.record_sensory_signals(frame_id="mixed", signals=(a, b))
        with self.assertRaises(ValueError):
            session.record_sensory_signals(frame_id="dupe", signals=(a, a))


if __name__ == "__main__":
    unittest.main()
