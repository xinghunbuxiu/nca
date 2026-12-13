import unittest
from nca.sensory_signal_bridge import SensorySignalObservation
from nca.temporal_signal_association import TemporalRelation, TemporalSignalAssociationLearner

def frame(tick, active):
    return tuple(SensorySignalObservation(tick, mod, ch, (0.0, 0.0),
                 0.8 if ch in active else 0.0)
                 for mod, ch in (("touch", "a"), ("thermal", "b")))

class TemporalSignalAssociationTests(unittest.TestCase):
    def test_simultaneous(self):
        learner = TemporalSignalAssociationLearner(max_lag=0)
        for t in range(6):
            learner.observe_frame(frame(t, {"a", "b"} if t in (0, 2, 4) else set()))
        pair = next(x for x in learner.associations() if x.source[1]=="a" and x.target[1]=="b")
        self.assertEqual(pair.relation, TemporalRelation.SIMULTANEOUS_ASSOCIATION)

    def test_repeated_precedence_not_causation(self):
        learner = TemporalSignalAssociationLearner(max_lag=1)
        for t in range(8):
            learner.observe_frame(frame(t, {"a"} if t in (0,3,6) else {"b"} if t in (1,4,7) else set()))
        pair = next(x for x in learner.associations()
                    if x.source[1]=="a" and x.target[1]=="b" and x.lag==1)
        self.assertEqual(pair.relation, TemporalRelation.PRECEDES_ASSOCIATION)
        self.assertAlmostEqual(pair.conditional_probability, 1.0)

    def test_unrelated_patterns_not_selected(self):
        learner = TemporalSignalAssociationLearner(max_lag=0)
        for t in range(8):
            learner.observe_frame(frame(t, {"a"} if t in (0,2,4,6) else {"b"}))
        self.assertFalse(any(x.source[1]=="a" and x.target[1]=="b" for x in learner.associations()))

    def test_missing_ticks_not_interpolated(self):
        learner = TemporalSignalAssociationLearner(max_lag=1, minimum_support=1)
        learner.observe_frame(frame(0, {"a"})); learner.observe_frame(frame(2, {"b"}))
        self.assertEqual(learner.associations(), ())

    def test_unsampled_channel_is_not_counted_as_inactive(self):
        learner = TemporalSignalAssociationLearner(max_lag=1, minimum_support=1)
        learner.observe_frame(frame(0, {"a"},))
        # At the next tick only A is sampled; B is unknown, not inactive.
        learner.observe_frame(tuple(SensorySignalObservation(1, "touch", "a", (0.0, 0.0), 0.0),))
        self.assertFalse(any(x.source[1] == "a" and x.target[1] == "b"
                             for x in learner.associations()))

    def test_duplicate_and_nonmonotonic_frames_rejected(self):
        learner = TemporalSignalAssociationLearner()
        f = frame(0, {"a"})
        with self.assertRaises(ValueError): learner.observe_frame(f + (f[0],))
        learner.observe_frame(f)
        with self.assertRaises(ValueError): learner.observe_frame(frame(0, {"b"}))

if __name__ == "__main__": unittest.main()
