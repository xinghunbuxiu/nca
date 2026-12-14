import unittest

from nca.active_exploration import MotorCommand
from nca.attention import AttentionSelector
from nca.body_signal_integration import BodySignalIntegrator
from nca.cellular_touch_adaptation import AdaptiveCellularTouchSensor
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject
from nca.episode_memory import EpisodeLedger
from nca.memory_accessibility import MemoryAccessibility
from nca.sensory_attention import encode_sensory_frame
from nca.sensory_signal_bridge import touch_signals


class SensoryAttentionCompetition98Tests(unittest.TestCase):
    def setUp(self):
        self.world = EmbodiedWorld((
            PhysicalObject("hidden-left", (0.4, 0.0), 0.25, 0.9, 0.7),
            PhysicalObject("hidden-upper", (0.0, 0.4), 0.25, 0.9, 0.7),
        ))
        self.body = Body(position=(0.0, 0.0))
        self.step = self.world.execute(self.body, MotorCommand("two-contacts", (0.0, 0.0), 0.8))
        self.assertEqual(self.step.contact_count, 2)
        self.sensor = AdaptiveCellularTouchSensor(sectors=8)
        self.transduced = self.sensor.read(self.step.perceptions)
        self.field = BodySignalIntegrator(sectors=8).integrate(self.transduced)
        self.signals = touch_signals(self.transduced, sectors=8)

    def encode(self, capacity, frame_id):
        ledger = EpisodeLedger(origin_namespace="competition-test")
        memory = MemoryAccessibility(ledger)
        result = encode_sensory_frame(frame_id=frame_id, signals=self.signals,
            selector=AttentionSelector(), attention_capacity=capacity, ledger=ledger,
            memory=memory, encoding_strength=0.8)
        return result, ledger, memory

    def test_two_physical_contacts_remain_two_spatial_activities(self):
        change = next(item for item in self.field.summaries
                      if item.mode.value == "change_sensitive")
        self.assertEqual(change.active_sector_count, 2)
        self.assertEqual(sum(item.change_sensitive > 0 for item in self.field.sectors), 2)

    def test_attention_capacity_limits_encoded_channels(self):
        one, _, one_memory = self.encode(1.0, "capacity-one")
        two, _, two_memory = self.encode(2.0, "capacity-two")
        four, _, four_memory = self.encode(4.0, "capacity-four")
        self.assertEqual(len(one.attention.attended), 1)
        self.assertEqual(len(two.attention.attended), 2)
        self.assertEqual(len(four.attention.attended), 4)
        self.assertEqual(len(one_memory.traces), 1)
        self.assertEqual(len(two_memory.traces), 1)
        self.assertEqual(len(four_memory.traces), 1)
        self.assertEqual(len(one.memory_trace.cue_signature), 1)
        self.assertEqual(len(two.memory_trace.cue_signature), 2)
        self.assertEqual(len(four.memory_trace.cue_signature), 4)

    def test_capacity_one_selects_one_channel_not_a_whole_contact(self):
        result, _, _ = self.encode(1.0, "channel-granularity")
        self.assertEqual(len(result.attention.attended), 1)
        self.assertEqual(len(result.attention.unattended_signal_ids), 3)

    def test_equal_priority_tie_break_is_input_order_independent(self):
        first, _, _ = self.encode(1.0, "tie-first")
        reverse_ledger = EpisodeLedger(origin_namespace="competition-reverse")
        reverse_memory = MemoryAccessibility(reverse_ledger)
        reversed_result = encode_sensory_frame(frame_id="tie-reversed", signals=tuple(reversed(self.signals)),
            selector=AttentionSelector(), attention_capacity=1.0, ledger=reverse_ledger,
            memory=reverse_memory, encoding_strength=0.8)
        self.assertEqual(first.attention.attended[0].signal_id,
                         reversed_result.attention.attended[0].signal_id)

    def test_hidden_world_object_ids_do_not_enter_episode_payload(self):
        result, _, _ = self.encode(4.0, "no-world-id-leak")
        self.assertNotIn("hidden-left", result.event.payload_json)
        self.assertNotIn("hidden-upper", result.event.payload_json)


if __name__ == "__main__":
    unittest.main()
