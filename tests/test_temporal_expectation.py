import unittest
from nca.sensory_signal_bridge import SensorySignalObservation
from nca.temporal_signal_association import TemporalSignalAssociationLearner
from nca.temporal_expectation import ExpectationStatus, TemporalExpectationMemory

def frame(tick, active, include=("a", "b")):
    return tuple(SensorySignalObservation(tick, "touch", ch, (0.0, 0.0),
                 0.8 if ch in active else 0.0) for ch in include)

class TemporalExpectationTests(unittest.TestCase):
    def trained(self):
        learner = TemporalSignalAssociationLearner(max_lag=1, minimum_support=2, minimum_lift=1.5)
        for tick in range(8):
            active = {"a"} if tick in (0, 3, 6) else {"b"} if tick in (1, 4, 7) else set()
            learner.observe_frame(frame(tick, active))
        memory = TemporalExpectationMemory(minimum_support=2, weaken_below=0.8)
        memory.learn_from(learner)
        expectation = next(x for x in memory.expectations if x.source[1] == "a" and x.target[1] == "b" and x.lag == 1)
        return memory, expectation

    def test_repeated_experience_forms_expectation(self):
        _, item = self.trained()
        self.assertGreaterEqual(item.support, 2)
        self.assertEqual(item.successes, 3)
        self.assertEqual(item.misses, 0)
        self.assertEqual(item.confidence, 1.0)

    def test_later_activation_reinforces_expectation(self):
        memory, before = self.trained()
        memory.observe_frame(frame(8, {"a"}), event_id="frame-8")
        memory.observe_frame(frame(9, {"b"}), event_id="frame-9")
        after = next(x for x in memory.expectations if x.source == before.source and x.target == before.target and x.lag == 1)
        self.assertEqual(after.successes, before.successes + 1)
        self.assertEqual(after.confidence, 1.0)

    def test_zero_is_miss_but_unsampled_is_unknown(self):
        memory, before = self.trained()
        memory.observe_frame(frame(8, {"a"}), event_id="frame-8")
        memory.observe_frame(frame(9, set()), event_id="frame-9-zero")
        after = next(x for x in memory.expectations if x.source == before.source and x.target == before.target and x.lag == 1)
        self.assertEqual(after.misses, before.misses + 1)
        self.assertEqual(after.status, ExpectationStatus.WEAKENED)

        memory, before = self.trained()
        memory.observe_frame(frame(8, {"a"}), event_id="frame-8")
        memory.observe_frame(frame(9, set(), include=("a",)), event_id="frame-9-unknown")
        after = next(x for x in memory.expectations if x.source == before.source and x.target == before.target and x.lag == 1)
        self.assertEqual(after.misses, before.misses)
        self.assertEqual(after.unobserved, before.unobserved + 1)

    def test_duplicate_event_id_rejected(self):
        memory, _ = self.trained()
        memory.observe_frame(frame(8, {"a"}), event_id="same")
        with self.assertRaises(ValueError):
            memory.observe_frame(frame(9, {"b"}), event_id="same")

if __name__ == "__main__":
    unittest.main()
