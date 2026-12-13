import unittest
from nca.sensory_signal_bridge import SensorySignalObservation
from nca.temporal_signal_association import TemporalSignalAssociationLearner
from nca.temporal_expectation import ExpectationStatus, TemporalEvidenceFreshness, TemporalExpectationMemory
from nca.cognitive_session import CognitiveInteractionSession
from nca.episode_memory import EpisodeEventType, EpisodeLedger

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

    def test_ledger_provenance_and_both_memories_survive_round_trip(self):
        session = CognitiveInteractionSession()
        learner = TemporalSignalAssociationLearner(max_lag=1, minimum_support=2, minimum_lift=1.5)
        memory = TemporalExpectationMemory(minimum_support=2, weaken_below=0.8)
        sensory_ids = []
        for tick in range(8):
            active = {"a"} if tick in (0, 3, 6) else {"b"} if tick in (1, 4, 7) else set()
            signals = frame(tick, active)
            event = session.record_sensory_signals(frame_id=f"p75-{tick}", signals=signals)
            sensory_ids.append(event.event_id)
            learner.observe_frame(signals)
        recorded = session.learn_temporal_expectations(learner, memory)
        self.assertTrue(recorded)
        self.assertEqual(session.record_temporal_expectation_updates(memory), ())
        expectation_event = next(x for x in recorded
                                 if x.payload["source"][1] == "a"
                                 and x.payload["target"][1] == "b"
                                 and x.payload["lag"] == 1)
        self.assertEqual(set(expectation_event.parent_event_ids), set(sensory_ids))
        self.assertEqual(set(expectation_event.payload["source_event_ids"]), set(sensory_ids))
        self.assertEqual(len(session.ledger.evidence_origin_ids(expectation_event.event_id)), 8)

        restored_ledger = EpisodeLedger.from_json(session.ledger.to_json())
        restored_memory = TemporalExpectationMemory.from_json(memory.to_json())
        self.assertEqual(restored_ledger.to_json(), session.ledger.to_json())
        self.assertEqual(restored_memory.to_json(), memory.to_json())

        resumed = CognitiveInteractionSession(ledger=restored_ledger)
        for tick, active in ((8, {"a"}), (9, {"b"})):
            signals = frame(tick, active)
            event = resumed.record_sensory_signals(frame_id=f"resume-{tick}", signals=signals)
            restored_memory.observe_ledger_event(resumed.ledger, event.event_id)
        snapshots = resumed.record_temporal_expectation_updates(restored_memory)
        updated = next(x for x in snapshots
                       if x.payload["source"][1] == "a"
                       and x.payload["target"][1] == "b"
                       and x.payload["lag"] == 1)
        self.assertEqual(updated.payload["successes"], expectation_event.payload["successes"] + 1)
        self.assertIn("sensory:resume-8", updated.parent_event_ids)
        self.assertIn("sensory:resume-9", updated.parent_event_ids)
        self.assertIn(expectation_event.event_id, updated.parent_event_ids)
        self.assertEqual(
            TemporalExpectationMemory.from_json(restored_memory.to_json()).to_json(),
            restored_memory.to_json(),
        )

    def test_stale_evidence_does_not_rewrite_historical_confidence(self):
        learner = TemporalSignalAssociationLearner(max_lag=1, minimum_support=2, minimum_lift=1.5)
        for tick in range(8):
            active = {"a"} if tick in (0, 3, 6) else {"b"} if tick in (1, 4, 7) else set()
            learner.observe_frame(frame(tick, active))
        memory = TemporalExpectationMemory(minimum_support=2, weaken_below=0.8, freshness_window_ticks=2)
        memory.learn_from(learner)
        item = next(x for x in memory.expectations if x.source[1] == "a" and x.target[1] == "b" and x.lag == 1)
        original = (item.successes, item.misses, item.confidence)
        for tick in (8, 9, 10):
            memory.observe_frame(frame(tick, set()), event_id=f"quiet-{tick}")
        stale = next(x for x in memory.expectations if x.source == item.source and x.target == item.target and x.lag == 1)
        self.assertEqual(memory.freshness(stale), TemporalEvidenceFreshness.STALE)
        self.assertEqual((stale.successes, stale.misses, stale.confidence), original)
        self.assertEqual(memory.recent_counts(stale), (0, 0))

    def test_new_support_restores_freshness_and_recent_counts(self):
        memory, before = self.trained()
        memory.freshness_window_ticks = 2
        for tick in (8, 9, 10):
            memory.observe_frame(frame(tick, set()), event_id=f"quiet-{tick}")
        stale = next(x for x in memory.expectations if x.source == before.source and x.target == before.target and x.lag == 1)
        self.assertEqual(memory.freshness(stale), TemporalEvidenceFreshness.STALE)
        memory.observe_frame(frame(11, {"a"}), event_id="support-trigger")
        memory.observe_frame(frame(12, {"b"}), event_id="support-result")
        current = next(x for x in memory.expectations if x.source == before.source and x.target == before.target and x.lag == 1)
        self.assertEqual(memory.freshness(current), TemporalEvidenceFreshness.CURRENT)
        self.assertEqual(memory.recent_counts(current), (1, 0))
        self.assertEqual(current.confidence, 1.0)

    def test_repeated_recent_counterevidence_weakens_without_erasing_history(self):
        memory, before = self.trained()
        for tick in range(8, 14, 2):
            memory.observe_frame(frame(tick, {"a"}), event_id=f"counter-trigger-{tick}")
            memory.observe_frame(frame(tick + 1, set()), event_id=f"counter-result-{tick}")
        after = next(x for x in memory.expectations if x.source == before.source and x.target == before.target and x.lag == 1)
        self.assertEqual(after.misses, before.misses + 3)
        self.assertEqual(after.successes, before.successes)
        self.assertLess(after.confidence, before.confidence)
        self.assertEqual(after.status, ExpectationStatus.WEAKENED)
        self.assertEqual(memory.recent_counts(after), (0, 3))

    def test_freshness_configuration_and_recent_evidence_survive_round_trip(self):
        memory, _ = self.trained()
        memory.freshness_window_ticks = 3
        memory.observe_frame(frame(8, {"a"}), event_id="persist-trigger")
        memory.observe_frame(frame(9, {"b"}), event_id="persist-result")
        restored = TemporalExpectationMemory.from_json(memory.to_json())
        self.assertEqual(restored.freshness_window_ticks, 3)
        item = next(x for x in restored.expectations if x.source[1] == "a" and x.target[1] == "b" and x.lag == 1)
        self.assertEqual(restored.recent_counts(item), (1, 0))
        self.assertEqual(restored.freshness(item), TemporalEvidenceFreshness.CURRENT)

    def test_recent_counts_expire_even_without_new_outcomes(self):
        memory, before = self.trained()
        memory.freshness_window_ticks = 2
        memory.observe_frame(frame(8, {"a"}), event_id="recent-trigger")
        memory.observe_frame(frame(9, {"b"}), event_id="recent-success")
        after = next(x for x in memory.expectations if x.source == before.source and x.target == before.target and x.lag == 1)
        self.assertEqual(memory.recent_counts(after), (1, 0))
        for tick in (10, 11, 12):
            memory.observe_frame(frame(tick, set()), event_id=f"no-new-outcome-{tick}")
        stale = next(x for x in memory.expectations if x.source == before.source and x.target == before.target and x.lag == 1)
        self.assertEqual(memory.freshness(stale), TemporalEvidenceFreshness.STALE)
        self.assertEqual(memory.recent_counts(stale), (0, 0))

    def test_duplicate_event_id_rejected(self):
        memory, _ = self.trained()
        memory.observe_frame(frame(8, {"a"}), event_id="same")
        with self.assertRaises(ValueError):
            memory.observe_frame(frame(9, {"b"}), event_id="same")

if __name__ == "__main__":
    unittest.main()
