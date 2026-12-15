"""Prototype 114: historical cutoffs are explicit and tick ends require closure."""
import unittest

from experiments.historical_state_cutoff_semantics_114 import (
    UnclosedTickError,
    replay_prefix,
    resolve_at_event,
    resolve_tick_end,
    resolve_tick_start,
    view_at,
)
from nca.learning_understanding import LearningUnderstandingSystem


class HistoricalStateCutoffSemantics114Tests(unittest.TestCase):
    def setUp(self):
        self.system = LearningUnderstandingSystem(individual_id="person-114")
        self.cat = self.system.learning.learn("猫属于动物。", source_id="source-cat")
        self.dog = self.system.learning.learn("狗属于动物。", source_id="source-dog")
        self.system.cognitive_time.advance(2)
        self.tick_two_start_count = len(self.system.ledger.events)
        self.bird = self.system.learning.learn("鸟属于动物。", source_id="source-bird")

    def test_at_event_includes_the_named_event_and_excludes_later_events(self):
        cutoff = resolve_at_event(self.system, self.dog.knowledge_event_id)
        view = view_at(self.system, cutoff)
        self.assertEqual(view.ledger.events[-1].event_id, self.dog.knowledge_event_id)
        self.assertEqual(len(view.knowledge.facts), 2)
        self.assertNotIn(self.bird.knowledge_event_id,
                         {event.event_id for event in view.ledger.events})

    def test_tick_start_is_after_entry_event_and_before_same_tick_learning(self):
        cutoff = resolve_tick_start(self.system, 2)
        view = view_at(self.system, cutoff)
        self.assertEqual(cutoff["event_count"], self.tick_two_start_count)
        self.assertEqual(view.cognitive_time.current_tick, 2)
        self.assertEqual(len(view.knowledge.facts), 2)
        self.assertNotIn(self.bird.knowledge_event_id,
                         {event.event_id for event in view.ledger.events})

    def test_tick_zero_start_is_the_empty_initial_prefix(self):
        view = view_at(self.system, resolve_tick_start(self.system, 0))
        self.assertEqual(len(view.ledger.events), 0)
        self.assertEqual(view.cognitive_time.current_tick, 0)
        self.assertEqual(len(view.knowledge.facts), 0)

    def test_tick_end_is_the_last_prefix_before_the_next_advance(self):
        self.system.cognitive_time.advance(3)
        cutoff = resolve_tick_end(self.system, 2)
        view = view_at(self.system, cutoff)
        self.assertIn(self.bird.knowledge_event_id,
                      {event.event_id for event in view.ledger.events})
        self.assertEqual(view.cognitive_time.current_tick, 2)
        self.assertEqual(len(view.knowledge.facts), 3)
        self.assertEqual(
            self.system.ledger.events[cutoff["event_count"]].event_type.value,
            "COGNITIVE_TIME_ADVANCED",
        )

    def test_open_current_tick_has_no_proven_tick_end(self):
        with self.assertRaises(UnclosedTickError):
            resolve_tick_end(self.system, 2)

    def test_unknown_or_unentered_tick_is_rejected(self):
        with self.assertRaises(ValueError):
            resolve_tick_start(self.system, 1)
        with self.assertRaises(ValueError):
            resolve_tick_end(self.system, 9)

    def test_invalid_prefix_bounds_are_rejected(self):
        with self.assertRaises(ValueError):
            replay_prefix(self.system, True)
        with self.assertRaises(ValueError):
            replay_prefix(self.system, len(self.system.ledger.events) + 1)


if __name__ == "__main__":
    unittest.main()
