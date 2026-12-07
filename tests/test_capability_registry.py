import copy
import threading
import unittest

from nca.capability_registry import (
    CapabilityNotFound, CapabilityRegistryError, CapabilityVersionConflict,
    InMemoryCapabilityRegistry, InvalidCapabilityTransition,
)


def manifest():
    return {
        "schema": "NCA-CAPABILITY-MANIFEST",
        "schema_version": "0.1.0",
        "capability_id": "knowledge.retrieve",
        "capability_type": "retrieval",
        "version": "0.1.0",
        "contract_version": "0.1.0",
        "title": "Knowledge retrieval",
        "description": "Retrieve relevant immutable knowledge records.",
        "inputs": {"schema_ref": "schemas/retrieval-input.schema.json"},
        "outputs": {"schema_ref": "schemas/retrieval-output.schema.json"},
        "execution": {
            "determinism": "CONDITIONALLY_DETERMINISTIC",
            "side_effects": "READ_ONLY",
            "retry_safety": "SAFE",
            "default_timeout_ms": 5000,
        },
        "resources": {"max_memory_mb": 256, "max_parallelism": 4},
        "security": {
            "data_classification": "INTERNAL",
            "network_access": "NONE",
            "filesystem_access": "READ_ONLY",
        },
        "runtime": {
            "language": "python",
            "version_range": ">=3.11,<4",
            "entrypoint": "nca.retrieval:retrieve",
        },
    }


class CapabilityRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = InMemoryCapabilityRegistry()
        self.manifest = manifest()

    def test_register_starts_in_draft(self):
        registered = self.registry.register(self.manifest)
        self.assertEqual(registered.status, "DRAFT")
        self.assertTrue(registered.manifest_digest.startswith("sha256:"))

    def test_same_manifest_registration_is_idempotent(self):
        first = self.registry.register(self.manifest)
        second = self.registry.register(copy.deepcopy(self.manifest))
        self.assertEqual(first, second)
        self.assertEqual(len(self.registry.events()), 1)

    def test_same_version_different_content_is_conflict(self):
        self.registry.register(self.manifest)
        changed = copy.deepcopy(self.manifest)
        changed["description"] = "Different behavior under the same version"
        with self.assertRaises(CapabilityVersionConflict):
            self.registry.register(changed)

    def test_multiple_versions_coexist(self):
        self.registry.register(self.manifest)
        second = copy.deepcopy(self.manifest)
        second["version"] = "0.2.0"
        self.registry.register(second)
        self.assertEqual(len(self.registry.list(capability_id="knowledge.retrieve")), 2)

    def test_registration_cannot_skip_draft(self):
        with self.assertRaises(InvalidCapabilityTransition):
            self.registry.register(self.manifest, initial_status="ACTIVE")

    def test_legal_lifecycle(self):
        self.registry.register(self.manifest)
        self.assertEqual(self.registry.transition(
            "knowledge.retrieve", "0.1.0", "QUALIFIED", reason="contract tests passed"
        ).status, "QUALIFIED")
        self.assertEqual(self.registry.transition(
            "knowledge.retrieve", "0.1.0", "ACTIVE", reason="approved for use"
        ).status, "ACTIVE")
        self.assertEqual(self.registry.transition(
            "knowledge.retrieve", "0.1.0", "DEPRECATED", reason="superseded"
        ).status, "DEPRECATED")
        self.assertEqual(self.registry.transition(
            "knowledge.retrieve", "0.1.0", "DISABLED", reason="retired"
        ).status, "DISABLED")

    def test_illegal_lifecycle_transition_rejected(self):
        self.registry.register(self.manifest)
        with self.assertRaises(InvalidCapabilityTransition):
            self.registry.transition(
                "knowledge.retrieve", "0.1.0", "ACTIVE", reason="skip qualification"
            )

    def test_disabled_is_terminal(self):
        self.registry.register(self.manifest)
        self.registry.transition("knowledge.retrieve", "0.1.0", "DISABLED",
                                 reason="security hold")
        with self.assertRaises(InvalidCapabilityTransition):
            self.registry.transition("knowledge.retrieve", "0.1.0", "DRAFT",
                                     reason="try to re-enable")

    def test_unknown_version_raises_not_found(self):
        with self.assertRaises(CapabilityNotFound):
            self.registry.get("knowledge.retrieve", "9.9.9")

    def test_returned_manifest_cannot_mutate_registry(self):
        self.registry.register(self.manifest)
        fetched = self.registry.get("knowledge.retrieve", "0.1.0")
        fetched.manifest["description"] = "caller mutation"
        self.assertNotEqual(
            self.registry.get("knowledge.retrieve", "0.1.0").manifest["description"],
            "caller mutation",
        )

    def test_events_are_ordered_and_filterable(self):
        self.registry.register(self.manifest)
        self.registry.transition("knowledge.retrieve", "0.1.0", "QUALIFIED",
                                 reason="qualified")
        events = self.registry.events()
        self.assertEqual([event.sequence for event in events], [1, 2])
        self.assertEqual(self.registry.events(after_sequence=1), events[1:])
        self.assertEqual(events[1].previous_status, "DRAFT")

    def test_list_filters_by_status(self):
        self.registry.register(self.manifest)
        self.registry.transition("knowledge.retrieve", "0.1.0", "QUALIFIED",
                                 reason="qualified")
        rows = self.registry.list(statuses={"QUALIFIED"})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].status, "QUALIFIED")

    def test_invalid_status_filter_rejected(self):
        with self.assertRaises(CapabilityRegistryError):
            self.registry.list(statuses={"BOGUS"})

    def test_concurrent_registration_has_one_record_and_event(self):
        outcomes = []
        errors = []
        barrier = threading.Barrier(8)

        def register():
            try:
                barrier.wait()
                outcomes.append(self.registry.register(self.manifest))
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=register) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertEqual(len(outcomes), 8)
        self.assertEqual(len(self.registry.list()), 1)
        self.assertEqual(len(self.registry.events()), 1)


if __name__ == "__main__":
    unittest.main()
