import unittest

from nca.active_exploration import MotorCommand
from nca.attention import AttentionSelector
from nca.cellular_touch_adaptation import AdaptiveCellularTouchSensor
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject
from nca.episode_memory import EpisodeLedger
from nca.memory_accessibility import MemoryAccessibility
from nca.sensory_attention import encode_sensory_frame, sensory_signal_id
from nca.sensory_signal_bridge import SensorySignalObservation, touch_signals


class SensoryAttentionIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.sensor = AdaptiveCellularTouchSensor(sectors=8)
        self.ledger = EpisodeLedger(origin_namespace="touch-test")
        self.memory = MemoryAccessibility(self.ledger)
        self.selector = AttentionSelector()

    def contact_frame(self):
        world = EmbodiedWorld((PhysicalObject(
            "private-world-object", (1.0, 0.0), radius=0.25,
            resistance=0.9, surface_response=0.75,
        ),))
        body = Body(position=(0.55, 0.0))
        step = world.execute(body, MotorCommand("touch-contact", (0.0, 0.0), 0.8))
        if step.contact_count != 1:
            raise AssertionError("test setup did not produce geometric contact")
        return touch_signals(self.sensor.read(step.perceptions), sectors=8)

    def test_contact_flows_through_attention_into_trace_and_delayed_retrieval(self):
        signals = self.contact_frame()
        result = encode_sensory_frame(frame_id="touch-0", signals=signals, selector=self.selector,
            attention_capacity=1.0, ledger=self.ledger, memory=self.memory, encoding_strength=0.8)
        self.assertIsNotNone(result.memory_trace)
        self.assertEqual(len(result.attention.attended), 1)
        self.assertEqual(result.memory_trace.cue_signature, (result.attention.attended[0].signal_id,))
        payload = result.event.payload
        self.assertEqual(payload["frame_id"], "touch-0")
        self.assertEqual(payload["source_tick"], 0)
        self.assertEqual(payload["attended_signal_ids"], list(result.memory_trace.cue_signature))
        self.assertEqual(len(payload["attended_signals"]), 1)
        self.assertNotIn("private-world-object", result.event.payload_json)
        self.assertEqual(self.ledger.evidence_origin_ids(result.event.event_id),
                         ("touch-test:sensory:touch-0",))
        release = touch_signals(self.sensor.read(()), sectors=8)
        later = encode_sensory_frame(frame_id="touch-release", signals=release, selector=self.selector,
            attention_capacity=1.0, ledger=self.ledger, memory=self.memory, encoding_strength=0.8)
        self.assertEqual(later.attention.attended[0].signal_id, result.memory_trace.cue_signature[0])
        recalled = self.memory.retrieve(
            tuple(item.signal_id for item in later.attention.attended), tick=12, limit=5,
        )
        self.assertIn(result.event.event_id, tuple(item.event_id for item in recalled))
        self.assertEqual(self.ledger.get(result.event.event_id).payload["frame_id"], "touch-0")

    def test_unattended_channels_do_not_enter_ledger_or_memory(self):
        result = encode_sensory_frame(frame_id="touch-unattended", signals=self.contact_frame(),
            selector=self.selector, attention_capacity=0.0, ledger=self.ledger,
            memory=self.memory, encoding_strength=0.8)
        self.assertEqual(result.attention.attended, ())
        self.assertIsNone(result.memory_trace)
        payload_text = result.event.payload_json
        for signal_id in result.signal_ids:
            self.assertNotIn(signal_id, payload_text)
        self.assertEqual(result.event.payload["attended_signals"], [])
        self.assertEqual(self.memory.traces, ())

    def test_zero_activity_channels_are_not_attended(self):
        quiet = tuple(SensorySignalObservation(0, "mechanical_receptor", "sustained",
            (float(index), 1.0), 0.0, 0.0) for index in range(2))
        result = encode_sensory_frame(frame_id="quiet", signals=quiet, selector=self.selector,
            attention_capacity=5.0, ledger=self.ledger, memory=self.memory, encoding_strength=0.8)
        self.assertEqual(result.attention.attended, ())
        self.assertIsNone(result.memory_trace)

    def test_signal_identity_repeats_across_frames_for_same_channel_location(self):
        first = SensorySignalObservation(0, "touch", "sustained", (1.0, 0.0), 0.5)
        later = SensorySignalObservation(4, "touch", "sustained", (1.0, 0.0), 0.2)
        self.assertEqual(sensory_signal_id(first), sensory_signal_id(later))

    def test_duplicate_channel_location_in_frame_is_rejected(self):
        signal = SensorySignalObservation(0, "touch", "sustained", (1.0, 0.0), 0.5)
        with self.assertRaises(ValueError):
            encode_sensory_frame(frame_id="duplicate", signals=(signal, signal),
                selector=self.selector, attention_capacity=1.0, ledger=self.ledger,
                memory=self.memory, encoding_strength=0.8)


if __name__ == "__main__":
    unittest.main()
