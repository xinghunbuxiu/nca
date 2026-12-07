import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from nca.execution_trace import (
    ExecutionEnvelopeError, loads_execution_envelope, validate_execution_envelope,
)


DIGEST = "sha256:" + "a" * 64


def envelope():
    return {
        "schema": "NCA-EXECUTION-ENVELOPE",
        "schema_version": "0.1.0",
        "execution_id": "exec:0001",
        "trace_id": "trace:0001",
        "capability_id": "knowledge.retrieve",
        "capability_version": "0.1.0",
        "contract_version": "0.1.0",
        "worker_id": "worker:local-1",
        "workflow_id": "workflow:learn-1",
        "attempt": 1,
        "status": "SUCCEEDED",
        "created_at": "2026-12-07T10:00:00Z",
        "started_at": "2026-12-07T10:00:01Z",
        "finished_at": "2026-12-07T10:00:02Z",
        "input_refs": [{
            "object_id": "cas:sha256:" + "b" * 64,
            "digest": DIGEST,
            "schema_ref": "schemas/retrieval-input.schema.json",
            "size_bytes": 128,
        }],
        "output_refs": [{
            "object_id": "cas:sha256:" + "c" * 64,
            "digest": "sha256:" + "d" * 64,
            "schema_ref": "schemas/retrieval-output.schema.json",
            "size_bytes": 256,
        }],
        "event_refs": [{
            "event_id": "event:learn-1",
            "event_digest": "sha256:" + "e" * 64,
        }],
        "config_digest": "sha256:" + "f" * 64,
        "metrics": {
            "wall_time_ms": 1000,
            "cpu_time_ms": 700,
            "queue_wait_ms": 20,
            "peak_memory_bytes": 1048576,
            "input_bytes": 128,
            "output_bytes": 256,
        },
    }


class ExecutionEnvelopeTests(unittest.TestCase):
    def test_valid_success_envelope(self):
        row = envelope()
        self.assertIs(validate_execution_envelope(row), row)

    def test_strict_json_bytes_round_trip(self):
        raw = json.dumps(envelope(), ensure_ascii=False).encode("utf-8")
        self.assertEqual(loads_execution_envelope(raw)["execution_id"], "exec:0001")

    def test_duplicate_json_keys_rejected(self):
        raw = json.dumps(envelope())
        raw = raw.replace('"schema_version": "0.1.0",',
                          '"schema_version": "0.1.0", "schema_version": "0.1.0",')
        with self.assertRaisesRegex(ExecutionEnvelopeError, "duplicate object key"):
            loads_execution_envelope(raw)

    def test_non_finite_json_number_rejected(self):
        raw = json.dumps(envelope()).replace('"wall_time_ms": 1000', '"wall_time_ms": NaN')
        with self.assertRaisesRegex(ExecutionEnvelopeError, "non-finite"):
            loads_execution_envelope(raw)

    def test_json_schema_is_valid_and_accepts_fixture(self):
        path = Path(__file__).resolve().parents[1] / "schemas" / "nca-execution-envelope.schema.json"
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(envelope())

    def test_unknown_top_level_field_rejected(self):
        row = envelope()
        row["payload"] = {"large": "inline"}
        with self.assertRaisesRegex(ExecutionEnvelopeError, "unknown fields"):
            validate_execution_envelope(row)

    def test_unknown_object_reference_field_rejected(self):
        row = envelope()
        row["input_refs"][0]["raw_text"] = "must be an object reference"
        with self.assertRaisesRegex(ExecutionEnvelopeError, "unknown fields"):
            validate_execution_envelope(row)

    def test_queued_execution_has_no_start_or_finish(self):
        row = envelope()
        row["status"] = "QUEUED"
        row.pop("started_at")
        row.pop("finished_at")
        self.assertEqual(validate_execution_envelope(row)["status"], "QUEUED")

    def test_running_execution_requires_start_and_forbids_finish(self):
        row = envelope()
        row["status"] = "RUNNING"
        row.pop("finished_at")
        self.assertEqual(validate_execution_envelope(row)["status"], "RUNNING")
        row.pop("started_at")
        with self.assertRaisesRegex(ExecutionEnvelopeError, "requires started_at"):
            validate_execution_envelope(row)

    def test_terminal_execution_requires_finish(self):
        row = envelope()
        row.pop("finished_at")
        with self.assertRaisesRegex(ExecutionEnvelopeError, "terminal execution requires"):
            validate_execution_envelope(row)

    def test_failed_execution_requires_structured_error(self):
        row = envelope()
        row["status"] = "FAILED"
        row["error"] = {"code": "INPUT_INVALID", "message": "Bad input", "retryable": False}
        self.assertEqual(validate_execution_envelope(row)["status"], "FAILED")
        row.pop("error")
        with self.assertRaisesRegex(ExecutionEnvelopeError, "requires structured error"):
            validate_execution_envelope(row)

    def test_error_is_forbidden_on_success(self):
        row = envelope()
        row["error"] = {"code": "FAILED", "message": "bad", "retryable": False}
        with self.assertRaisesRegex(ExecutionEnvelopeError, "only valid"):
            validate_execution_envelope(row)

    def test_timestamp_requires_timezone(self):
        row = envelope()
        row["created_at"] = "2026-12-07T10:00:00"
        with self.assertRaisesRegex(ExecutionEnvelopeError, "timezone offset"):
            validate_execution_envelope(row)

    def test_execution_timestamps_must_be_monotonic(self):
        row = envelope()
        row["started_at"] = "2026-12-07T09:59:59Z"
        with self.assertRaisesRegex(ExecutionEnvelopeError, "cannot precede created_at"):
            validate_execution_envelope(row)
        row = envelope()
        row["finished_at"] = "2026-12-07T10:00:00Z"
        with self.assertRaisesRegex(ExecutionEnvelopeError, "cannot precede started_at"):
            validate_execution_envelope(row)

    def test_parent_cannot_be_self(self):
        row = envelope()
        row["parent_execution_id"] = row["execution_id"]
        with self.assertRaisesRegex(ExecutionEnvelopeError, "cannot be its own parent"):
            validate_execution_envelope(row)

    def test_duplicate_object_reference_rejected(self):
        row = envelope()
        row["input_refs"].append(dict(row["input_refs"][0]))
        with self.assertRaisesRegex(ExecutionEnvelopeError, "duplicate object reference"):
            validate_execution_envelope(row)

    def test_duplicate_event_reference_rejected(self):
        row = envelope()
        row["event_refs"].append(dict(row["event_refs"][0]))
        with self.assertRaisesRegex(ExecutionEnvelopeError, "duplicate event reference"):
            validate_execution_envelope(row)

    def test_boolean_is_not_a_metric_integer(self):
        row = envelope()
        row["metrics"]["wall_time_ms"] = True
        with self.assertRaisesRegex(ExecutionEnvelopeError, "integer"):
            validate_execution_envelope(row)

    def test_invalid_digest_rejected(self):
        row = envelope()
        row["config_digest"] = "sha256:BAD"
        with self.assertRaisesRegex(ExecutionEnvelopeError, "sha256"):
            validate_execution_envelope(row)


if __name__ == "__main__":
    unittest.main()
