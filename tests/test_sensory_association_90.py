import unittest
from nca.attention import AttentionResult, AttendedSignal
from nca.sensory_association import SensoryFrame, SensoryAssociationBuilder

def frame(frame_id, tick, attended, unattended=()):
    return SensoryFrame(frame_id, tick, AttentionResult(
        float(len(attended)), float(len(attended)),
        tuple(AttendedSignal(x, "visual", 0.8, 0.8, 1.0) for x in attended),
        tuple(unattended)))

class SensoryAssociation90Tests(unittest.TestCase):
    def test_same_frame_cooccurrence_forms_association(self):
        builder = SensoryAssociationBuilder()
        builder.add_frame(frame("f1", 0, ("shape:a", "color:red")))
        edge, = builder.associations
        self.assertEqual((edge.left_signal_id, edge.right_signal_id), ("color:red", "shape:a"))
        self.assertEqual(edge.simultaneous_count, 1)
        self.assertEqual(edge.temporal_count, 0)
        self.assertEqual(edge.source_frame_ids, ("f1",))

    def test_temporal_proximity_is_weaker_than_simultaneous(self):
        same = SensoryAssociationBuilder(repetition_gain=0.5)
        same.add_frame(frame("s", 0, ("a", "b")))
        near = SensoryAssociationBuilder(temporal_window=3, temporal_scale=2, repetition_gain=0.5)
        near.extend((frame("a1", 0, ("a",)), frame("b1", 1, ("b",))))
        self.assertGreater(same.associations[0].strength, near.associations[0].strength)
        self.assertEqual(near.associations[0].temporal_count, 1)

    def test_repetition_strengthens_association(self):
        once = SensoryAssociationBuilder(repetition_gain=0.2)
        once.add_frame(frame("f1", 0, ("a", "b")))
        repeated = SensoryAssociationBuilder(repetition_gain=0.2)
        repeated.extend((frame("f1", 0, ("a", "b")), frame("f2", 1, ("a", "b"))))
        self.assertGreater(repeated.associations[0].strength, once.associations[0].strength)
        self.assertEqual(repeated.associations[0].simultaneous_count, 2)
        self.assertEqual(repeated.associations[0].temporal_count, 1)

    def test_unattended_signals_do_not_form_edges(self):
        builder = SensoryAssociationBuilder()
        builder.add_frame(frame("f1", 0, ("a",), ("b", "c")))
        self.assertEqual(builder.associations, ())

    def test_temporal_window_excludes_distant_frames(self):
        builder = SensoryAssociationBuilder(temporal_window=2)
        builder.extend((frame("f1", 0, ("a",)), frame("f2", 3, ("b",))))
        self.assertEqual(builder.associations, ())

    def test_provenance_retains_contributing_frames(self):
        builder = SensoryAssociationBuilder()
        builder.extend((frame("f1", 0, ("a", "b")), frame("f2", 1, ("a", "b"))))
        edge, = builder.associations
        self.assertEqual(edge.source_frame_ids, ("f1", "f2"))

    def test_invalid_order_duplicate_ids_and_parameters(self):
        with self.assertRaises(ValueError):
            SensoryAssociationBuilder(temporal_scale=0)
        with self.assertRaises(ValueError):
            SensoryAssociationBuilder().extend((frame("f1", 2, ("a",)), frame("f2", 1, ("b",))))
        builder = SensoryAssociationBuilder()
        builder.add_frame(frame("f1", 0, ("a",)))
        with self.assertRaises(ValueError):
            builder.add_frame(frame("f1", 1, ("b",)))

if __name__ == "__main__":
    unittest.main()
