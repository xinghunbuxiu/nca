import copy
import unittest

from nca.capability_graph import (
    CapabilityDependencyCycle, CapabilityGraphError,
    InactiveCapabilityDependency, normalized_graph, validate_and_order,
)
from nca.capability_registry import InMemoryCapabilityRegistry


def capability_manifest(capability_id):
    return {
        "schema": "NCA-CAPABILITY-MANIFEST",
        "schema_version": "0.1.0",
        "capability_id": capability_id,
        "capability_type": "processing",
        "version": "1.0.0",
        "contract_version": "1.0.0",
        "title": capability_id,
        "description": "Graph test fixture",
        "inputs": {"schema_ref": "schemas/input.json"},
        "outputs": {"schema_ref": "schemas/output.json"},
        "execution": {
            "determinism": "DETERMINISTIC",
            "side_effects": "PURE",
            "retry_safety": "SAFE",
            "default_timeout_ms": 1000,
        },
        "resources": {"max_memory_mb": 64, "max_parallelism": 1},
        "security": {
            "data_classification": "PUBLIC",
            "network_access": "NONE",
            "filesystem_access": "NONE",
        },
        "runtime": {
            "language": "python",
            "version_range": ">=3.11,<4",
            "entrypoint": "nca.example:run",
        },
    }


class CapabilityGraphTests(unittest.TestCase):
    def test_empty_graph(self):
        self.assertEqual(validate_and_order([]), [])

    def test_deterministic_topological_order(self):
        tasks = [
            {"task_id": "final", "capability_id": "result.merge",
             "version": "1.0.0", "depends_on": ["left", "right"]},
            {"task_id": "right", "capability_id": "text.analyze",
             "version": "1.0.0", "depends_on": ["source"]},
            {"task_id": "source", "capability_id": "source.read",
             "version": "1.0.0"},
            {"task_id": "left", "capability_id": "image.analyze",
             "version": "1.0.0", "depends_on": ["source"]},
        ]
        expected = ["source", "left", "right", "final"]
        self.assertEqual(validate_and_order(tasks), expected)
        self.assertEqual(validate_and_order(list(reversed(tasks))), expected)

    def test_cycle_is_rejected(self):
        tasks = [
            {"task_id": "a", "capability_id": "task.a", "version": "1.0.0",
             "depends_on": ["b"]},
            {"task_id": "b", "capability_id": "task.b", "version": "1.0.0",
             "depends_on": ["a"]},
        ]
        with self.assertRaises(CapabilityDependencyCycle):
            validate_and_order(tasks)

    def test_self_dependency_is_rejected(self):
        task = [{"task_id": "a", "capability_id": "task.a", "version": "1.0.0",
                 "depends_on": ["a"]}]
        with self.assertRaises(CapabilityDependencyCycle):
            validate_and_order(task)

    def test_unknown_dependency_is_rejected(self):
        task = [{"task_id": "a", "capability_id": "task.a", "version": "1.0.0",
                 "depends_on": ["missing"]}]
        with self.assertRaisesRegex(CapabilityGraphError, "unknown task"):
            validate_and_order(task)

    def test_duplicate_task_id_is_rejected(self):
        tasks = [
            {"task_id": "a", "capability_id": "task.a", "version": "1.0.0"},
            {"task_id": "a", "capability_id": "task.b", "version": "1.0.0"},
        ]
        with self.assertRaisesRegex(CapabilityGraphError, "duplicate task_id"):
            validate_and_order(tasks)

    def test_duplicate_dependency_is_rejected(self):
        tasks = [{"task_id": "a", "capability_id": "task.a", "version": "1.0.0"},
                 {"task_id": "b", "capability_id": "task.b", "version": "1.0.0",
                  "depends_on": ["a", "a"]}]
        with self.assertRaisesRegex(CapabilityGraphError, "duplicates"):
            validate_and_order(tasks)

    def test_invalid_semver_is_rejected(self):
        tasks = [{"task_id": "a", "capability_id": "task.a", "version": "v1"}]
        with self.assertRaisesRegex(CapabilityGraphError, "semantic version"):
            validate_and_order(tasks)

    def test_registry_requires_exact_active_version(self):
        registry = InMemoryCapabilityRegistry()
        registry.register(capability_manifest("task.a"))
        task = [{"task_id": "a", "capability_id": "task.a", "version": "1.0.0"}]
        with self.assertRaises(InactiveCapabilityDependency):
            validate_and_order(task, registry)
        registry.transition("task.a", "1.0.0", "QUALIFIED", reason="tests passed")
        registry.transition("task.a", "1.0.0", "ACTIVE", reason="approved")
        self.assertEqual(validate_and_order(task, registry), ["a"])

    def test_missing_registry_version_is_rejected(self):
        registry = InMemoryCapabilityRegistry()
        task = [{"task_id": "a", "capability_id": "task.a", "version": "1.0.0"}]
        with self.assertRaises(InactiveCapabilityDependency):
            validate_and_order(task, registry)

    def test_normalized_graph_preserves_topological_order_and_detaches(self):
        tasks = [
            {"task_id": "b", "capability_id": "task.b", "version": "1.0.0",
             "depends_on": ["a"]},
            {"task_id": "a", "capability_id": "task.a", "version": "1.0.0"},
        ]
        normalized = normalized_graph(tasks)
        self.assertEqual([row["task_id"] for row in normalized], ["a", "b"])
        normalized[0]["depends_on"].append("mutation")
        self.assertEqual(tasks[1].get("depends_on"), None)

    def test_input_must_be_task_iterable(self):
        with self.assertRaises(CapabilityGraphError):
            validate_and_order({"task_id": "a"})


if __name__ == "__main__":
    unittest.main()
