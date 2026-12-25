import unittest

from nca.clarification_episodes import ClarificationEpisodeRegistry


class ClarificationEpisodeRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = ClarificationEpisodeRegistry("session-a")

    def test_open_resolve_and_snapshot_round_trip(self):
        episode = self.registry.open("turn-2", "它们属于动物吗？", ["猫", "狗"])
        resolved = self.registry.transition(
            episode["episode_id"], "RESOLVED", transition_turn_id="turn-3",
            reason="user explicitly selected 猫")
        self.assertEqual(resolved["status"], "RESOLVED")
        self.assertEqual(self.registry.pending(), [])
        restored = ClarificationEpisodeRegistry.restore(self.registry.snapshot())
        self.assertEqual(restored.snapshot(), self.registry.snapshot())

    def test_superseded_episode_is_durable_and_not_pending(self):
        episode = self.registry.open("turn-2", "它们属于动物吗？", ["猫", "狗"])
        ended = self.registry.transition(
            episode["episode_id"], "SUPERSEDED", transition_turn_id="turn-3",
            reason="new topic")
        self.assertEqual(ended["status"], "SUPERSEDED")
        self.assertIsNone(self.registry.get_open_for_cue("turn-2"))

    def test_terminal_episode_cannot_transition_again(self):
        episode = self.registry.open("turn-2", "它们属于动物吗？", ["猫", "狗"])
        self.registry.transition(episode["episode_id"], "ABANDONED",
                                 transition_turn_id="turn-3")
        with self.assertRaisesRegex(ValueError, "terminal"):
            self.registry.transition(episode["episode_id"], "RESOLVED",
                                     transition_turn_id="turn-4")

    def test_rejects_forged_event_sequence(self):
        episode = self.registry.open("turn-2", "它们属于动物吗？", ["猫", "狗"])
        payload = self.registry.snapshot()
        payload["events"][0]["sequence"] = True
        with self.assertRaisesRegex(ValueError, "sequence or ID"):
            ClarificationEpisodeRegistry.restore(payload)

    def test_rejects_forged_transition_evidence(self):
        episode = self.registry.open("turn-2", "它们属于动物吗？", ["猫", "狗"])
        self.registry.transition(episode["episode_id"], "SUPERSEDED",
                                 transition_turn_id="turn-3", reason="new topic")
        payload = self.registry.snapshot()
        payload["events"][1]["payload"]["transition_turn_id"] = "forged"
        with self.assertRaisesRegex(ValueError, "transition evidence diverges"):
            ClarificationEpisodeRegistry.restore(payload)

    def test_rejects_unknown_episode_event(self):
        self.registry.open("turn-2", "它们属于动物吗？", ["猫", "狗"])
        payload = self.registry.snapshot()
        payload["events"][0]["episode_id"] = "unknown"
        with self.assertRaisesRegex(ValueError, "unknown episode"):
            ClarificationEpisodeRegistry.restore(payload)


if __name__ == "__main__":
    unittest.main()
