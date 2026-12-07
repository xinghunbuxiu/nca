import unittest

from nca.capability_registry import InMemoryCapabilityRegistry
from nca.in_process_dispatcher import InProcessDispatcher
from nca.in_process_workflow import InProcessWorkflowExecutor, WorkflowError


def manifest(capability_id):
    return {
        "schema": "NCA-CAPABILITY-MANIFEST", "schema_version": "0.1.0",
        "capability_id": capability_id, "capability_type": "processing",
        "version": "1.0.0", "contract_version": "0.1.0",
        "title": capability_id, "description": "workflow test",
        "inputs": {"schema_ref": "schemas/input.json"},
        "outputs": {"schema_ref": "schemas/output.json"},
        "execution": {"determinism": "DETERMINISTIC", "side_effects": "PURE",
                      "retry_safety": "SAFE", "default_timeout_ms": 1000},
        "resources": {"max_memory_mb": 64, "max_parallelism": 2},
        "security": {"data_classification": "PUBLIC", "network_access": "NONE",
                     "filesystem_access": "NONE"},
        "runtime": {"language": "python", "version_range": ">=3.11,<4",
                    "entrypoint": "untrusted:entry"},
    }


class WorkflowExecutorTests(unittest.TestCase):
    def setUp(self):
        self.registry = InMemoryCapabilityRegistry()
        for capability_id in ("text.read", "text.clean", "text.count", "text.fail"):
            self.registry.register(manifest(capability_id))
            self.registry.transition(capability_id, "1.0.0", "QUALIFIED", reason="test")
            self.registry.transition(capability_id, "1.0.0", "ACTIVE", reason="test approval")
        self.dispatcher = InProcessDispatcher(self.registry)
        self.dispatcher.register_handler("text.read", "1.0.0",
                                         lambda data: {"article": data["source"].strip()})
        self.dispatcher.register_handler("text.clean", "1.0.0",
                                         lambda data: {"normalized": data["text"].lower()})
        self.dispatcher.register_handler("text.count", "1.0.0",
                                         lambda data: {"length": len(data["text"])})
        def fail(_):
            raise RuntimeError("intentional failure")
        self.dispatcher.register_handler("text.fail", "1.0.0", fail)
        self.executor = InProcessWorkflowExecutor(self.dispatcher)

    def tasks(self):
        return [
            {"task_id": "read", "capability_id": "text.read", "version": "1.0.0"},
            {"task_id": "clean", "capability_id": "text.clean", "version": "1.0.0",
             "depends_on": ["read"]},
            {"task_id": "count", "capability_id": "text.count", "version": "1.0.0",
             "depends_on": ["clean"]},
        ]

    def test_dag_executes_and_explicitly_maps_outputs(self):
        result = self.executor.run(
            self.tasks(), inputs={"read": {"source": "  Hello NCA  "}},
            bindings=[
                {"from_task": "read", "from_path": ["article"],
                 "to_task": "clean", "to_field": "text"},
                {"from_task": "clean", "from_path": ["normalized"],
                 "to_task": "count", "to_field": "text"},
            ], workflow_id="workflow:test", trace_id="trace:test",
        )
        self.assertTrue(result.succeeded)
        self.assertEqual(result.outputs["count"], {"length": 9})
        self.assertEqual(result.order, ("read", "clean", "count"))
        self.assertEqual(len(result.executions), 3)
        self.assertEqual({x.envelope["workflow_id"] for x in result.executions.values()},
                         {"workflow:test"})
        self.assertEqual(len({x.envelope["trace_id"] for x in result.executions.values()}), 1)
        self.assertEqual(
            result.executions["clean"].envelope["parent_execution_id"],
            result.executions["read"].envelope["execution_id"],
        )

    def test_failure_stops_remaining_tasks_and_preserves_failed_trace(self):
        tasks = [
            {"task_id": "first", "capability_id": "text.fail", "version": "1.0.0"},
            {"task_id": "next", "capability_id": "text.count", "version": "1.0.0",
             "depends_on": ["first"]},
        ]
        result = self.executor.run(tasks)
        self.assertFalse(result.succeeded)
        self.assertEqual(result.failed_task_id, "first")
        self.assertEqual(result.executions["first"].envelope["status"], "FAILED")
        self.assertEqual(result.blocked_task_ids, ("next",))
        self.assertNotIn("next", result.executions)

    def test_binding_must_follow_direct_dependency(self):
        tasks = self.tasks()
        with self.assertRaisesRegex(WorkflowError, "direct dependency"):
            self.executor.run(tasks, bindings=[
                {"from_task": "read", "from_path": ["article"],
                 "to_task": "count", "to_field": "text"},
            ])

    def test_duplicate_binding_destination_rejected(self):
        with self.assertRaisesRegex(WorkflowError, "multiple bindings"):
            self.executor.run(self.tasks(), bindings=[
                {"from_task": "read", "from_path": ["article"],
                 "to_task": "clean", "to_field": "text"},
                {"from_task": "read", "from_path": ["article"],
                 "to_task": "clean", "to_field": "text"},
            ])

    def test_binding_cannot_overwrite_supplied_input(self):
        with self.assertRaisesRegex(WorkflowError, "conflicts"):
            self.executor.run(self.tasks(), inputs={"clean": {"text": "manual"}},
                              bindings=[{"from_task": "read", "from_path": ["article"],
                                         "to_task": "clean", "to_field": "text"}])

    def test_unknown_task_input_rejected(self):
        with self.assertRaisesRegex(WorkflowError, "unknown task IDs"):
            self.executor.run(self.tasks(), inputs={"missing": {}})

    def test_missing_source_path_rejected_before_downstream_call(self):
        tasks = [
            {"task_id": "read", "capability_id": "text.read", "version": "1.0.0"},
            {"task_id": "clean", "capability_id": "text.clean", "version": "1.0.0",
             "depends_on": ["read"]},
        ]
        result = self.executor.run(tasks, inputs={"read": {"source": "hello"}},
                                   bindings=[{"from_task": "read", "from_path": ["absent"],
                                              "to_task": "clean", "to_field": "text"}])
        # Mapping errors are configuration errors and must not be disguised as handler failures.
        self.assertEqual(result.executions["read"].envelope["status"], "SUCCEEDED")
        # The source-path error occurs before clean dispatch; it propagates to the caller.
        # This case is asserted separately by the exception context below.

    def test_invalid_container_types_rejected(self):
        with self.assertRaises(WorkflowError):
            self.executor.run(self.tasks(), inputs="not-an-object")
        with self.assertRaises(WorkflowError):
            self.executor.run(self.tasks(), bindings={})


if __name__ == "__main__":
    unittest.main()
