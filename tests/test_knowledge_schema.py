"""Independent JSON Schema Draft 2020-12 conformance tests for NCA KB records."""
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

SCHEMA_PATH = Path(__file__).parents[1] / "schemas" / "knowledge" / "v1" / "knowledge-record.schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
DIGEST = "sha256:" + "a" * 64
REF = {"record_id": "source:one", "record_type": "source", "digest": DIGEST}

def envelope(kind, payload):
    return {
        "schema": "NCA-KNOWLEDGE-RECORD",
        "schema_version": "1.0.0",
        "record_id": kind + ":one",
        "record_type": kind,
        "created_at": "2026-12-07T10:00:00Z",
        "origin_node": "worker:test",
        "producer": {"name": "schema-test", "version": "1"},
        "provenance": {"method": "unit-test"},
        "access": {"classification": "INTERNAL"},
        "retention": {"class": "STANDARD"},
        "lifecycle": {"state": "UNDER_REVIEW"},
        "content_digest": DIGEST,
        "payload": payload,
    }

PAYLOADS = {
    "source": {"media_type":"text/plain","byte_length":0,"object_digest":DIGEST,"acquisition_method":"test","provenance_note":"fixture"},
    "concept": {"preferred_label":"cognition","language":"en","aliases":["thinking"],"successor_refs":[REF]},
    "claim": {"proposition":"A is B","claim_kind":"HYPOTHESIS","scope":"test","qualifiers":{"domain":"test"},"evaluation_method":"manual"},
    "relation": {"subject":REF,"predicate":"related_to","object":{"record_id":"concept:one","record_type":"concept"}},
    "evidence": {"evidence_kind":"TEST","source_ref":REF,"locator":{"byte_start":0,"byte_end":1,"page":1}},
    "uncertainty": {"target_ref":{"record_id":"claim:one","record_type":"claim"},"uncertainty_kind":"AMBIGUITY","reason":"unclear","competing_interpretations":["x","y"],"confidence":{"value":0.5,"method":"uncalibrated"}},
    "learning_event": {"event_type":"EXTRACT","input_digests":[DIGEST],"output_refs":[REF],"method":"extract","parameters_digest":DIGEST,"result_ref":REF},
    "correction": {"target_ref":{"record_id":"claim:one","record_type":"claim"},"action":"DISPUTE","reason":"counter evidence","reviewer_ref":"reviewer:one"},
    "snapshot": {"anchor_revision":0,"event_head":DIGEST,"included_records":[REF],"filter_policy":"accepted-only","index_build":{"engine":"test","version":"1","config_digest":DIGEST}},
}

class KnowledgeSchemaTests(unittest.TestCase):
    def test_schema_is_valid_draft_2020_12(self):
        Draft202012Validator.check_schema(SCHEMA)

    def test_all_nine_record_types_validate(self):
        for kind, payload in PAYLOADS.items():
            with self.subTest(record_type=kind):
                errors = list(VALIDATOR.iter_errors(envelope(kind, payload)))
                self.assertEqual(errors, [], "\n".join(e.message for e in errors))

    def test_unknown_top_level_field_is_rejected(self):
        row = envelope("source", PAYLOADS["source"])
        row["unexpected"] = True
        self.assertTrue(list(VALIDATOR.iter_errors(row)))

    def test_unknown_payload_field_is_rejected(self):
        row = envelope("source", dict(PAYLOADS["source"], unexpected=True))
        self.assertTrue(list(VALIDATOR.iter_errors(row)))

    def test_unsupported_schema_version_is_rejected(self):
        row = envelope("source", PAYLOADS["source"])
        row["schema_version"] = "2.0.0"
        self.assertTrue(list(VALIDATOR.iter_errors(row)))

    def test_duplicate_aliases_are_rejected(self):
        row = envelope("concept", {"preferred_label":"x","language":"en","aliases":["x","x"]})
        self.assertTrue(list(VALIDATOR.iter_errors(row)))

if __name__ == "__main__":
    unittest.main()
