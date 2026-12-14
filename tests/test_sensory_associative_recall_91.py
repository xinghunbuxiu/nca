import unittest

from nca.attention import AttentionResult, AttendedSignal
from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility
from nca.sensory_association import SensoryAssociation
from nca.sensory_associative_recall import retrieve_memories_from_current_perception


def attention(*ids):
    return AttentionResult(float(len(ids)), float(len(ids)),
        tuple(AttendedSignal(x, "visual", 0.9, 1.0) for x in ids), ())


def make_memory(rows):
    ledger = EpisodeLedger()
    memory = MemoryAccessibility(ledger, decay_rate=0.0)
    for index, (event_id, cues) in enumerate(rows):
        ledger.append(event_id=event_id, event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"features": list(cues)})
        memory.encode(event_id, cue_signature=cues, tick=index, encoding_strength=0.9)
    return memory


class SensoryAssociativeRecall91Tests(unittest.TestCase):
    def test_current_perception_spreads_to_retrieve_past_memory(self):
        memory = make_memory((("past-event", ("color:dark", "sound:low")),))
        edge = SensoryAssociation("texture:rough", "color:dark", 1, 0, 0.0, 0.8, ("frame-1",))
        result = retrieve_memories_from_current_perception(
            attention("texture:rough"), (edge,), memory, tick=10,
            max_hops=1, spread_factor=1.0)
        self.assertEqual(result.current_perceptual_signal_ids, ("texture:rough",))
        self.assertEqual(result.activated_associative_cues, ("color:dark",))
        candidate, = result.candidates
        self.assertEqual(candidate.event_id, "past-event")
        self.assertEqual(candidate.current_perceptual_cues, ())
        self.assertEqual(candidate.associative_memory_cues, ("color:dark",))
        self.assertEqual(candidate.sensory_association_frame_ids, ("frame-1",))

    def test_direct_perceptual_match_is_distinguished_from_associative_match(self):
        memory = make_memory((("past-event", ("texture:rough", "color:dark")),))
        edge = SensoryAssociation("texture:rough", "color:dark", 1, 0, 0.0, 0.8, ("frame-1",))
        result = retrieve_memories_from_current_perception(
            attention("texture:rough"), (edge,), memory, tick=10,
            max_hops=1, spread_factor=1.0)
        candidate, = result.candidates
        self.assertEqual(candidate.current_perceptual_cues, ("texture:rough",))
        self.assertEqual(candidate.associative_memory_cues, ("color:dark",))

    def test_unattended_signal_cannot_start_retrieval(self):
        memory = make_memory((("past-event", ("color:dark",)),))
        edge = SensoryAssociation("texture:rough", "color:dark", 1, 0, 0.0, 0.9, ("frame-1",))
        result = retrieve_memories_from_current_perception(
            attention(), (edge,), memory, tick=10)
        self.assertEqual(result.candidates, ())

    def test_weak_association_below_threshold_does_not_retrieve(self):
        memory = make_memory((("past-event", ("color:dark",)),))
        edge = SensoryAssociation("texture:rough", "color:dark", 1, 0, 0.0, 0.1, ("frame-1",))
        result = retrieve_memories_from_current_perception(
            attention("texture:rough"), (edge,), memory, tick=10,
            max_hops=1, spread_factor=1.0, minimum_activation=0.2)
        self.assertEqual(result.candidates, ())

    def test_hop_limit_bounds_associative_recall(self):
        memory = make_memory((("past-event", ("shape:round",)),))
        edges = (
            SensoryAssociation("touch:soft", "texture:rough", 1, 0, 0.0, 0.9, ("f1",)),
            SensoryAssociation("texture:rough", "shape:round", 1, 0, 0.0, 0.9, ("f2",)),
        )
        one = retrieve_memories_from_current_perception(
            attention("touch:soft"), edges, memory, tick=10, max_hops=1,
            spread_factor=1.0, minimum_activation=0.1)
        two = retrieve_memories_from_current_perception(
            attention("touch:soft"), edges, memory, tick=10, max_hops=2,
            spread_factor=1.0, minimum_activation=0.1)
        self.assertEqual(one.candidates, ())
        self.assertEqual(two.candidates[0].event_id, "past-event")
        self.assertEqual(two.candidates[0].sensory_association_frame_ids, ("f1", "f2"))

    def test_current_scene_and_memory_are_not_merged_as_fact(self):
        memory = make_memory((("past-event", ("color:dark",)),))
        edge = SensoryAssociation("texture:rough", "color:dark", 1, 0, 0.0, 0.9, ("f1",))
        result = retrieve_memories_from_current_perception(
            attention("texture:rough"), (edge,), memory, tick=10,
            max_hops=1, spread_factor=1.0)
        candidate, = result.candidates
        self.assertNotIn("color:dark", result.current_perceptual_signal_ids)
        self.assertIn("color:dark", candidate.associative_memory_cues)

    def test_invalid_parameters_and_edge_data_are_rejected(self):
        memory = make_memory((("past-event", ("color:dark",)),))
        with self.assertRaises(ValueError):
            retrieve_memories_from_current_perception(
                attention("texture:rough"), (), memory, tick=1, max_hops=9)
        bad = SensoryAssociation("texture:rough", "color:dark", 1, 0, 0.0, 1.2, ("f1",))
        with self.assertRaises(ValueError):
            retrieve_memories_from_current_perception(
                attention("texture:rough"), (bad,), memory, tick=1)


if __name__ == "__main__":
    unittest.main()
