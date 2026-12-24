import unittest

from nca.repair_episodes import RepairEpisodeRegistry


class RepairEpisodeRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = RepairEpisodeRegistry("session-a")
        self.trace = {"labels": ["CORRECTION"], "status": "MATCHED"}

    def test_tracks_multiple_independent_pending_repairs(self):
        first = self.registry.open("turn-1", "不对。", self.trace)
        second = self.registry.open("turn-2", "前面的结论不准确。", self.trace)
        self.assertEqual([item["episode_id"] for item in self.registry.pending()],
                         [first["episode_id"], second["episode_id"]])
        self.assertEqual(first["cue_turn_id"], "turn-1")
        self.assertEqual(second["cue_turn_id"], "turn-2")

    def test_completion_requires_one_exact_target_and_replacement_evidence(self):
        episode = self.registry.open("turn-1", "不对。", self.trace)
        with self.assertRaisesRegex(ValueError, "exactly one target"):
            self.registry.transition(episode["episode_id"], "COMPLETED",
                                     candidate_target_refs=[{"source": "old-a"}, {"source": "old-b"}],
                                     replacement_turn_id="turn-3", replacement_evidence="新事实")
        completed = self.registry.transition(
            episode["episode_id"], "COMPLETED",
            candidate_target_refs=[{"source": "old-a", "evidence": "旧事实"}],
            replacement_turn_id="turn-3", replacement_evidence="新事实")
        self.assertEqual(completed["status"], "COMPLETED")
        self.assertEqual(completed["replacement_turn_id"], "turn-3")
        self.assertEqual(self.registry.pending(), [])

    def test_ambiguous_episode_retains_all_candidates_without_selecting_one(self):
        episode = self.registry.open("turn-1", "不对。", self.trace)
        ambiguous = self.registry.transition(
            episode["episode_id"], "AMBIGUOUS",
            candidate_target_refs=[{"source": "old-a"}, {"source": "old-b"}],
            rationale="two exact-slot active candidates")
        self.assertEqual(len(ambiguous["candidate_target_refs"]), 2)
        self.assertEqual(ambiguous["replacement_turn_id"], None)
        self.assertEqual(len(self.registry.pending()), 1)
        selected = self.registry.transition(episode["episode_id"], "TARGETS_IDENTIFIED",
                                            candidate_target_refs=[{"source": "old-a"}])
        self.assertEqual(selected["status"], "TARGETS_IDENTIFIED")

    def test_episode_lifecycle_is_append_only_and_snapshot_restores(self):
        episode = self.registry.open("turn-1", "不对。", self.trace)
        self.registry.transition(episode["episode_id"], "NEEDS_REPLACEMENT")
        self.registry.transition(episode["episode_id"], "TARGETS_IDENTIFIED",
                                 candidate_target_refs=[{"source": "old-a"}])
        restored = RepairEpisodeRegistry.restore(self.registry.snapshot())
        self.assertEqual(restored.snapshot(), self.registry.snapshot())
        self.assertEqual(len(restored.events), 3)

    def test_terminal_episode_cannot_be_reopened_or_changed(self):
        episode = self.registry.open("turn-1", "不对。", self.trace)
        self.registry.transition(episode["episode_id"], "ABANDONED")
        with self.assertRaisesRegex(ValueError, "terminal"):
            self.registry.transition(episode["episode_id"], "OPEN")

    def test_rejects_forged_event_sequence(self):
        episode = self.registry.open("turn-1", "不对。", self.trace)
        payload = self.registry.snapshot()
        payload["events"][0]["sequence"] = 9
        with self.assertRaisesRegex(ValueError, "sequence or ownership"):
            RepairEpisodeRegistry.restore(payload)

    def test_rejects_episode_state_diverging_from_event_history(self):
        episode = self.registry.open("turn-1", "不对。", self.trace)
        payload = self.registry.snapshot()
        payload["episodes"][0]["status"] = "NEEDS_REPLACEMENT"
        with self.assertRaisesRegex(ValueError, "current state does not match"):
            RepairEpisodeRegistry.restore(payload)

    def test_rejects_lifecycle_payload_diverging_from_episode_projection(self):
        episode = self.registry.open("turn-1", "不对。", self.trace)
        self.registry.transition(episode["episode_id"], "NEEDS_REPLACEMENT")
        payload = self.registry.snapshot()
        payload["events"][1]["payload"]["candidate_target_refs"] = [{"source": "forged"}]
        with self.assertRaisesRegex(ValueError, "episode candidates diverge"):
            RepairEpisodeRegistry.restore(payload)

    def test_rejects_episode_event_reference_omission(self):
        episode = self.registry.open("turn-1", "不对。", self.trace)
        payload = self.registry.snapshot()
        payload["episodes"][0]["event_ids"] = []
        with self.assertRaisesRegex(ValueError, "must reference lifecycle events|history is inconsistent"):
            RepairEpisodeRegistry.restore(payload)

    def test_rejects_invalid_transition_in_forged_history(self):
        episode = self.registry.open("turn-1", "不对。", self.trace)
        self.registry.transition(episode["episode_id"], "ABANDONED")
        payload = self.registry.snapshot()
        event_id = "session-a:repair-event:3"
        payload["events"].append({
            "event_id": event_id,
            "sequence": 3,
            "episode_id": episode["episode_id"],
            "status": "NEEDS_REPLACEMENT",
            "payload": {
                "candidate_target_refs": [],
                "replacement_turn_id": None,
                "replacement_evidence": None,
                "rationale": "forged transition after terminal state",
            },
        })
        payload["episodes"][0]["event_ids"].append(event_id)
        payload["episodes"][0]["status"] = "NEEDS_REPLACEMENT"
        with self.assertRaisesRegex(ValueError, "invalid lifecycle transition"):
            RepairEpisodeRegistry.restore(payload)

    def test_open_rejects_duplicate_cue_turn(self):
        self.registry.open("turn-1", "不对。", self.trace)
        with self.assertRaisesRegex(ValueError, "already has"):
            self.registry.open("turn-1", "不对。", self.trace)


if __name__ == "__main__":
    unittest.main()
