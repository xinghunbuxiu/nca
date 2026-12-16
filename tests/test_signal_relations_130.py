import unittest
from experiments.signal_relations_130 import ObservationFrame, SignalRelationInducer, SignalValue


def frame(name, **values):
    return ObservationFrame(name, tuple(SignalValue(k, v) for k, v in values.items()))


class SignalRelationInducerTests(unittest.TestCase):
    def setUp(self):
        self.inducer = SignalRelationInducer()

    def test_repeated_same_direction(self):
        result = self.inducer.induce((frame("0", x=0,y=10), frame("1", x=2,y=12), frame("2", x=5,y=20)))
        self.assertEqual(result.patterns[0].status, "SAME_DIRECTION")
        self.assertEqual(len(result.patterns[0].observations), 2)

    def test_repeated_opposite_direction(self):
        result = self.inducer.induce((frame("0", a=1,b=9), frame("1", a=3,b=7), frame("2", a=8,b=2)))
        self.assertEqual(result.patterns[0].status, "OPPOSITE_DIRECTION")

    def test_single_transition_is_insufficient(self):
        result = self.inducer.induce((frame("0", x=0,y=0), frame("1", x=1,y=2)))
        self.assertEqual(result.patterns[0].status, "INSUFFICIENT")

    def test_changed_pattern_preserves_both_observations(self):
        result = self.inducer.induce((frame("0",x=0,y=0),frame("1",x=1,y=1),frame("2",x=2,y=0)))
        pattern = result.patterns[0]
        self.assertEqual(pattern.status, "VARIABLE")
        self.assertEqual([x.pattern for x in pattern.observations], ["SAME_DIRECTION","OPPOSITE_DIRECTION"])

    def test_zero_delta_is_not_directional_evidence(self):
        result = self.inducer.induce((frame("0",x=0,y=0),frame("1",x=0,y=2),frame("2",x=0,y=4)))
        self.assertEqual(result.patterns, ())

    def test_missing_signal_is_not_imputed(self):
        result = self.inducer.induce((frame("0",x=0,y=0),frame("1",x=1),frame("2",x=2,y=2)))
        self.assertEqual(result.patterns, ())
        self.assertEqual(result.unpaired_transitions, (("0","1"),("1","2")))

    def test_structure_has_no_semantic_entity_or_role_fields(self):
        result = self.inducer.induce((frame("0",left=0,right=0),frame("1",left=1,right=1),frame("2",left=2,right=3)))
        pattern = result.patterns[0]
        for name in ("entity","agent","patient","predicate"):
            self.assertFalse(hasattr(pattern,name))

    def test_frame_order_is_preserved(self):
        frames=(frame("0",x=0,y=0),frame("1",x=1,y=1),frame("2",x=2,y=2))
        forward=self.inducer.induce(frames)
        reverse=self.inducer.induce(tuple(reversed(frames)))
        self.assertNotEqual(forward.patterns[0].observations[0].before_frame_id,
                            reverse.patterns[0].observations[0].before_frame_id)

    def test_duplicate_frame_ids_rejected(self):
        with self.assertRaises(ValueError):
            self.inducer.induce((frame("x",a=1),frame("x",a=2)))

    def test_duplicate_signal_ids_rejected(self):
        bad=ObservationFrame("x",(SignalValue("a",1),SignalValue("a",2)))
        with self.assertRaises(ValueError):
            self.inducer.induce((bad,))


if __name__ == "__main__":
    unittest.main()
