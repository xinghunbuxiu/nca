"""Prototype 113: cognitive ticks do not uniquely identify ledger prefixes."""
import json
import unittest

from nca.episode_memory import EpisodeEventType, EpisodeLedger
from nca.learning_understanding import LearningUnderstandingSystem


class CognitiveTickPrefixMapping113Tests(unittest.TestCase):
    @staticmethod
    def replay_prefix(system, count):
        document = json.loads(system.ledger.to_json())
        if not isinstance(count, int) or isinstance(count, bool) or not 0 <= count <= len(document["events"]):
            raise ValueError("count must identify a valid ledger prefix")
        document["events"] = document["events"][:count]
        return EpisodeLedger.from_json(json.dumps(document, ensure_ascii=False))

    @staticmethod
    def view(system, count):
        ledger = CognitiveTickPrefixMapping113Tests.replay_prefix(system, count)
        return LearningUnderstandingSystem(ledger, individual_id=system.individual_id)

    def test_multiple_distinct_knowledge_prefixes_share_tick_zero(self):
        system = LearningUnderstandingSystem(individual_id="person-113")
        system.learning.learn("猫属于动物。", source_id="source-cat")
        after_cat = len(system.ledger.events)
        system.learning.learn("狗属于动物。", source_id="source-dog")
        after_dog = len(system.ledger.events)

        cat_view = self.view(system, after_cat)
        dog_view = self.view(system, after_dog)
        self.assertEqual(cat_view.cognitive_time.current_tick, 0)
        self.assertEqual(dog_view.cognitive_time.current_tick, 0)
        self.assertEqual(len(cat_view.knowledge.facts), 1)
        self.assertEqual(len(dog_view.knowledge.facts), 2)
        self.assertNotEqual(after_cat, after_dog)

    def test_advance_event_changes_tick_but_later_events_share_new_tick(self):
        system = LearningUnderstandingSystem(individual_id="person-113")
        system.learning.learn("猫属于动物。", source_id="source-cat")
        advance = system.cognitive_time.advance(2)
        immediately_after_advance = len(system.ledger.events)
        system.learning.learn("狗属于动物。", source_id="source-dog")
        after_dog = len(system.ledger.events)

        at_boundary = self.view(system, immediately_after_advance)
        after_learning = self.view(system, after_dog)
        self.assertEqual(at_boundary.cognitive_time.current_tick, 2)
        self.assertEqual(after_learning.cognitive_time.current_tick, 2)
        self.assertEqual(len(at_boundary.knowledge.facts), 1)
        self.assertEqual(len(after_learning.knowledge.facts), 2)
        self.assertEqual(advance.event_type, EpisodeEventType.COGNITIVE_TIME_ADVANCED)

    def test_event_tick_mapping_is_derivable_but_not_explicit_event_metadata(self):
        system = LearningUnderstandingSystem(individual_id="person-113")
        first = system.learning.learn("猫属于动物。", source_id="source-cat")
        advance = system.cognitive_time.advance(1)
        second = system.learning.learn("狗属于动物。", source_id="source-dog")

        tick = 0
        derived = {}
        for event in system.ledger.events:
            if event.event_type is EpisodeEventType.COGNITIVE_TIME_ADVANCED:
                tick = event.payload["tick"]
            derived[event.event_id] = tick

        self.assertEqual(derived[first.input_event_id], 0)
        self.assertEqual(derived[advance.event_id], 1)
        self.assertEqual(derived[second.input_event_id], 1)
        self.assertNotIn("cognitive_tick", system.ledger.get(first.input_event_id).payload)
        self.assertNotIn("cognitive_tick", system.ledger.get(second.input_event_id).payload)

    def test_invalid_prefix_bounds_are_rejected(self):
        system = LearningUnderstandingSystem(individual_id="person-113")
        system.learning.learn("猫属于动物。", source_id="source-cat")
        with self.assertRaises(ValueError):
            self.replay_prefix(system, len(system.ledger.events) + 1)
        with self.assertRaises(ValueError):
            self.replay_prefix(system, -1)
        with self.assertRaises(ValueError):
            self.replay_prefix(system, True)


if __name__ == "__main__":
    unittest.main()
