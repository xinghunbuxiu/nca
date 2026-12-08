import copy
import unittest

from nca.capability_registry import CapabilityNotFound, InMemoryCapabilityRegistry
from nca.in_process_dispatcher import (
    HandlerAlreadyRegistered, HandlerNotFound, InProcessDispatcher,
    InactiveCapability, DispatcherError,
)


def manifest(capability_id="text.normalize", version="1.0.0"):
    return {
        "schema": "NCA-CAPABILITY-MANIFEST", "schema_version": "0.1.0",
        "capability_id": capability_id, "capability_type": "processing",
        "version": version, "contract_version": "0.1.0",
        "title": "Normalize text", "description": "Test capability",
        "inputs": {"schema_ref": "schemas/text-input.schema.json"},
        "outputs": {"schema_ref": "schemas/text-output.schema.json"},
        "execution": {"determinism": "DETERMINISTIC", "side_effects": "PURE",
                      "retry_safety": "SAFE", "default_timeout_ms": 1000},
        "resources": {"max_memory_mb": 64, "max_parallelism": 2},
        "security": {"data_classification": "PUBLIC", "network_access": "NONE",
                     "filesystem_access": "NONE"},
        "runtime": {"language": "python", "version_range": ">=3.11,<4",
                    "entrypoint": "example:run"},
    }


class InProcessDispatcherTests(unittest.TestCase):
    def setUp(self):
        self.registry = InMemoryCapabilityRegistry()
        self.registry.register(manifest())
        self.registry.transition("text.normalize", "1.0.0", "QUALIFIED",
                                 reason="contract validated")
        self.registry.transition("text.normalize", "1.0.0", "ACTIVE",
                                 reason="approved")
        self.dispatcher = InProcessDispatcher(self.registry)

    def test_success_returns_output_and_valid_trace_references(self):
        self.dispatcher.register_handler("text.normalize", "1.0.0",
                                         lambda data: {"text": data["text"].strip().lower()})
        result = self.dispatcher.invoke("text.normalize", "1.0.0",
                                        {"text": " Hello "}, config={"mode": "safe"})
        self.assertEqual(result.output, {"text": "hello"})
        self.assertEqual(result.envelope["status"], "SUCCEEDED")
        self.assertEqual(len(result.envelope["input_refs"]), 1)
        self.assertEqual(len(result.envelope["output_refs"]), 1)
        self.assertEqual(self.dispatcher.get_object(
            result.envelope["output_refs"][0]["digest"]), b'{"text":"hello"}')

    def test_exact_version_is_required(self):
        self.dispatcher.register_handler("text.normalize", "1.0.0", lambda data: data)
        with self.assertRaises(CapabilityNotFound):
            self.dispatcher.invoke("text.normalize", "2.0.0", {})

    def test_only_active_capability_can_execute(self):
        self.registry.transition("text.normalize", "1.0.0", "DISABLED",
                                 reason="test disable")
        self.dispatcher.register_handler("text.normalize", "1.0.0", lambda data: data)
        with self.assertRaises(InactiveCapability):
            self.dispatcher.invoke("text.normalize", "1.0.0", {})

    def test_handler_must_be_explicitly_registered(self):
        with self.assertRaises(HandlerNotFound):
            self.dispatcher.invoke("text.normalize", "1.0.0", {})

    def test_duplicate_handler_registration_rejected(self):
        handler = lambda data: data
        self.dispatcher.register_handler("text.normalize", "1.0.0", handler)
        with self.assertRaises(HandlerAlreadyRegistered):
            self.dispatcher.register_handler("text.normalize", "1.0.0", handler)

    def test_handler_exception_is_preserved_in_failed_envelope(self):
        def broken(_):
            raise RuntimeError("controlled failure")
        self.dispatcher.register_handler("text.normalize", "1.0.0", broken)
        result = self.dispatcher.invoke("text.normalize", "1.0.0", {})
        self.assertIsNone(result.output)
        self.assertIn("controlled failure", result.error)
        self.assertEqual(result.envelope["status"], "FAILED")
        self.assertEqual(result.envelope["error"]["code"], "HANDLER_FAILED")
        self.assertIn("finished_at", result.envelope)

    def test_parent_and_workflow_trace_propagate(self):
        self.dispatcher.register_handler("text.normalize", "1.0.0", lambda data: data)
        result = self.dispatcher.invoke(
            "text.normalize", "1.0.0", {}, trace_id="trace:root",
            parent_execution_id="exec:parent", workflow_id="workflow:demo",
        )
        self.assertEqual(result.envelope["trace_id"], "trace:root")
        self.assertEqual(result.envelope["parent_execution_id"], "exec:parent")
        self.assertEqual(result.envelope["workflow_id"], "workflow:demo")

    def test_non_object_input_and_output_are_rejected(self):
        self.dispatcher.register_handler("text.normalize", "1.0.0", lambda data: [])
        with self.assertRaises(DispatcherError):
            self.dispatcher.invoke("text.normalize", "1.0.0", [])
        result = self.dispatcher.invoke("text.normalize", "1.0.0", {})
        self.assertEqual(result.envelope["status"], "FAILED")
        self.assertIn("JSON object", result.error)

    def test_non_json_input_rejected_before_execution(self):
        with self.assertRaises(DispatcherError):
            self.dispatcher.invoke("text.normalize", "1.0.0", {"bad": object()})

    def test_timeout_is_documented_as_advisory_and_validated(self):
        self.dispatcher.register_handler("text.normalize", "1.0.0", lambda data: data)
        with self.assertRaises(ValueError):
            self.dispatcher.invoke("text.normalize", "1.0.0", {}, timeout_ms=0)
        result = self.dispatcher.invoke("text.normalize", "1.0.0", {}, timeout_ms=1)
        self.assertIn("wall_time_ms", result.envelope["metrics"])


if __name__ == "__main__":
    unittest.main()
