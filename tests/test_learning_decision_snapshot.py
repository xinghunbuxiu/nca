import dataclasses
import unittest

from nca.learning_decision_snapshot import (
    DecisionSessionSnapshot,
    DecisionSessionSnapshotError,
)


class DecisionSessionSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.inputs = {
            "criteria": [{"criterion_id": "c1", "description": "Explain mechanism"}],
            "initial_assessments": [],
            "initial_evidence_lineage": [],
            "targets": [{"criterion_id": "c1", "intent": "EXPLAIN_MECHANISM"}],
            "gap_requirements": [{"gap_id": "c1", "required_artifact_types": ["source"]}],
            "actions": [{"action_id": "search", "cost": 2}],
            "available_permissions": ["external_search"],
            "budget": 10,
            "budget_unit": "credits",
            "max_actions": 3,
            "claim_proposals": [{"criterion_id": "c1", "claim": {"text": "candidate"}}],
        }
        self.versions = {
            "decision_cycle": "1.0.0",
            "question_generator": "2.1.0",
            "action_reviewer": "review-policy-7",
        }

    def snapshot(self):
        return DecisionSessionSnapshot.create(
            session_id="session-1",
            task_id="task-1",
            inputs=self.inputs,
            component_versions=self.versions,
        )

    def test_snapshot_is_immutable_from_caller_mutation(self):
        snapshot = self.snapshot()
        original_digest = snapshot.input_digest
        self.inputs["actions"][0]["cost"] = 999
        self.versions["action_reviewer"] = "latest"
        self.assertEqual(snapshot.input_digest, original_digest)
        self.assertEqual(snapshot.inputs()["actions"][0]["cost"], 2)
        self.assertEqual(snapshot.component_versions()["action_reviewer"], "review-policy-7")

    def test_canonical_digest_is_independent_of_mapping_key_order(self):
        first = self.snapshot()
        reordered = dict(reversed(list(self.inputs.items())))
        second = DecisionSessionSnapshot.create(
            session_id="session-1",
            task_id="task-1",
            inputs=reordered,
            component_versions=dict(reversed(list(self.versions.items()))),
        )
        self.assertEqual(first.input_digest, second.input_digest)

    def test_changed_input_changes_digest(self):
        first = self.snapshot()
        changed = dict(self.inputs)
        changed["budget"] = 11
        second = DecisionSessionSnapshot.create(
            session_id="session-1",
            task_id="task-1",
            inputs=changed,
            component_versions=self.versions,
        )
        self.assertNotEqual(first.input_digest, second.input_digest)

    def test_validation_detects_digest_tampering(self):
        snapshot = self.snapshot()
        altered = dataclasses.replace(snapshot, input_digest="sha256:" + "0" * 64)
        with self.assertRaisesRegex(DecisionSessionSnapshotError, "digest mismatch"):
            altered.validate()

    def test_rejects_missing_or_extra_input_fields(self):
        incomplete = dict(self.inputs)
        incomplete.pop("actions")
        with self.assertRaisesRegex(DecisionSessionSnapshotError, "missing"):
            DecisionSessionSnapshot.create(
                session_id="s", task_id="t", inputs=incomplete,
                component_versions=self.versions,
            )
        extended = dict(self.inputs, arbitrary_fallback=True)
        with self.assertRaisesRegex(DecisionSessionSnapshotError, "unsupported"):
            DecisionSessionSnapshot.create(
                session_id="s", task_id="t", inputs=extended,
                component_versions=self.versions,
            )

    def test_rejects_non_finite_numbers(self):
        invalid = dict(self.inputs, budget=float("nan"))
        with self.assertRaisesRegex(DecisionSessionSnapshotError, "finite canonical JSON"):
            DecisionSessionSnapshot.create(
                session_id="s", task_id="t", inputs=invalid,
                component_versions=self.versions,
            )

    def test_event_payload_contains_digest_and_pinned_versions(self):
        payload = self.snapshot().to_event_payload()
        self.assertEqual(payload["schema_version"], 1)
        self.assertTrue(payload["input_digest"].startswith("sha256:"))
        self.assertEqual(payload["component_versions"], self.versions)


if __name__ == "__main__":
    unittest.main()
