import unittest

from nca.cognition import Observation
from nca.learning_protocol import (
    LearningEvent, LearningProtocol, LearningProtocolLedger, LearningTask,
)


class LearningProtocolTests(unittest.TestCase):
    def setUp(self):
        self.protocol = LearningProtocol(
            "general-learning", "1.0",
            ("ORIENT", "OBSERVE", "REPRESENT", "HYPOTHESIZE", "TEST",
             "REVISE", "CONSOLIDATE", "TRANSFER", "REPORT"),
        )
        self.task = LearningTask(
            "task-zh-article", "general-learning", "1.0",
            "学习用户提供的文章", "本次文章及可检验的新句子",
        )
        self.ledger = LearningProtocolLedger(self.protocol, (self.task,))
        self.article = Observation.create(
            "article-1", "春天来了。小草发芽。", "user-supplied-article", "text"
        )

    def event(self, event_id, event_type, **kwargs):
        return LearningEvent(event_id, self.task.task_id, event_type, **kwargs)

    def test_separates_protocol_objective_and_source_material(self):
        self.assertEqual(self.ledger.protocol.protocol_id, "general-learning")
        self.assertEqual(self.ledger.tasks[0].objective, "学习用户提供的文章")
        self.assertEqual(self.ledger.state(self.task.task_id).attached_observation_ids, ())

    def test_material_and_steps_are_traceable(self):
        self.ledger.append(self.event(
            "material-1", "MATERIAL_ATTACHED", observation=self.article
        ))
        self.ledger.append(self.event(
            "step-1", "STEP_RECORDED", stage="OBSERVE",
            note="已检查原文结构",
            evidence_observation_ids=("article-1",),
        ))
        state = self.ledger.state(self.task.task_id)
        self.assertEqual(state.status, "ACTIVE")
        self.assertEqual(state.attached_observation_ids, ("article-1",))
        self.assertEqual(state.completed_stages, ("OBSERVE",))

    def test_step_cannot_reference_unattached_material(self):
        with self.assertRaisesRegex(ValueError, "unattached"):
            self.ledger.append(self.event(
                "step-1", "STEP_RECORDED", stage="OBSERVE",
                evidence_observation_ids=("missing",),
            ))

    def test_protocol_stage_is_explicit_but_objective_is_not_hardcoded(self):
        with self.assertRaisesRegex(ValueError, "not defined"):
            self.ledger.append(self.event(
                "step-1", "STEP_RECORDED", stage="TRANSLATE",
            ))
        other = LearningTask(
            "task-math", "general-learning", "1.0",
            "从材料中学习一个数学规律", "限定的练习集合",
        )
        self.ledger.add_task(other)
        self.assertEqual(self.ledger.state("task-math").status, "OPEN")

    def test_pause_resume_block_unblock_and_close(self):
        self.ledger.append(self.event(
            "material-1", "MATERIAL_ATTACHED", observation=self.article
        ))
        self.ledger.append(self.event("pause", "PAUSED", note="等待更多材料"))
        self.assertEqual(self.ledger.state(self.task.task_id).status, "PAUSED")
        self.ledger.append(self.event("resume", "RESUMED"))
        self.assertEqual(self.ledger.state(self.task.task_id).status, "ACTIVE")
        self.ledger.append(self.event("block", "BLOCKED", note="缺少可验证反馈"))
        self.assertEqual(self.ledger.state(self.task.task_id).status, "BLOCKED")
        self.ledger.append(self.event("unblock", "UNBLOCKED"))
        self.assertEqual(self.ledger.state(self.task.task_id).status, "ACTIVE")
        self.ledger.append(self.event("close", "CLOSED", note="本轮任务结束"))
        self.assertEqual(self.ledger.state(self.task.task_id).status, "CLOSED")
        with self.assertRaisesRegex(ValueError, "closed task"):
            self.ledger.append(self.event("late", "PAUSED", note="late"))

    def test_unblocking_an_open_task_restores_open_not_active(self):
        self.ledger.append(self.event("block", "BLOCKED", note="needs input"))
        self.ledger.append(self.event("unblock", "UNBLOCKED"))
        self.assertEqual(self.ledger.state(self.task.task_id).status, "OPEN")

    def test_event_retry_idempotency_and_conflicting_reuse(self):
        event = self.event("pause", "PAUSED", note="wait")
        self.assertTrue(self.ledger.append(event))
        self.assertFalse(self.ledger.append(event))
        with self.assertRaises(ValueError):
            self.ledger.append(self.event("pause", "PAUSED", note="different"))
        self.assertEqual(self.ledger.state(self.task.task_id).event_count, 1)

    def test_observation_id_conflict_rejected(self):
        self.ledger.append(self.event(
            "material-1", "MATERIAL_ATTACHED", observation=self.article
        ))
        changed = Observation.create("article-1", "different text", "source")
        with self.assertRaisesRegex(ValueError, "reused"):
            self.ledger.append(self.event(
                "material-2", "MATERIAL_ATTACHED", observation=changed
            ))

    def test_snapshot_restore_replays_same_state_and_events(self):
        self.ledger.append(self.event(
            "material-1", "MATERIAL_ATTACHED", observation=self.article
        ))
        self.ledger.append(self.event(
            "step-1", "STEP_RECORDED", stage="OBSERVE",
            evidence_observation_ids=("article-1",),
        ))
        self.ledger.append(self.event("pause", "PAUSED", note="pause for review"))
        snapshot = self.ledger.snapshot()
        restored = LearningProtocolLedger.restore(snapshot)
        self.assertEqual(restored.snapshot(), snapshot)
        self.assertEqual(
            restored.state(self.task.task_id), self.ledger.state(self.task.task_id)
        )

    def test_rejects_wrong_protocol_version(self):
        wrong = LearningTask("wrong", "general-learning", "2.0", "objective", "scope")
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.ledger.add_task(wrong)

    def test_rejects_malformed_snapshot(self):
        snapshot = self.ledger.snapshot()
        snapshot["unexpected"] = 1
        with self.assertRaises(ValueError):
            LearningProtocolLedger.restore(snapshot)


if __name__ == "__main__":
    unittest.main()
