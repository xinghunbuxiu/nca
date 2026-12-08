import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from nca.capability_contract import (
    CapabilityManifestError, loads_manifest, validate_manifest,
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
        "description": "Retrieve relevant immutable knowledge records with provenance.",
        "tags": ["knowledge", "retrieval"],
        "inputs": {"schema_ref": "schemas/retrieval-input.schema.json",
                   "media_type": "application/json"},
        "outputs": {"schema_ref": "schemas/retrieval-output.schema.json",
                    "media_type": "application/json"},
        "execution": {
            "determinism": "CONDITIONALLY_DETERMINISTIC",
            "side_effects": "READ_ONLY",
            "retry_safety": "SAFE",
            "default_timeout_ms": 5000,
        },
        "resources": {
            "max_memory_mb": 256,
            "max_cpu_cores": 1,
            "max_parallelism": 4,
            "requires_gpu": False,
        },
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


class CapabilityContractTests(unittest.TestCase):
    def test_valid_manifest(self):
        row = manifest()
        self.assertIs(validate_manifest(row), row)

    def test_json_schema_is_valid_and_accepts_reference_manifest(self):
        schema_path = Path(__file__).resolve().parents[1] / "schemas" / "nca-capability-manifest.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(manifest())

    def test_json_schema_rejects_unknown_fields(self):
        schema_path = Path(__file__).resolve().parents[1] / "schemas" / "nca-capability-manifest.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        row = manifest()
        row["unexpected"] = True
        errors = list(Draft202012Validator(schema).iter_errors(row))
        self.assertTrue(errors)

    def test_optional_fields_can_be_omitted(self):
        row = manifest()
        row.pop("tags")
        row["resources"].pop("max_cpu_cores")
        row["resources"].pop("requires_gpu")
        self.assertEqual(validate_manifest(row)["capability_id"], "knowledge.retrieve")

    def test_unknown_top_level_field_rejected(self):
        row = manifest()
        row["worker_id"] = "worker-1"
        with self.assertRaisesRegex(CapabilityManifestError, "unknown fields"):
            validate_manifest(row)

    def test_unknown_nested_field_rejected(self):
        row = manifest()
        row["execution"]["placement"] = "REMOTE"
        with self.assertRaisesRegex(CapabilityManifestError, "unknown fields"):
            validate_manifest(row)

    def test_schema_version_is_pinned(self):
        row = manifest()
        row["schema_version"] = "0.2.0"
        with self.assertRaisesRegex(CapabilityManifestError, "unsupported version"):
            validate_manifest(row)

    def test_semver_is_required(self):
        row = manifest()
        row["version"] = "v1"
        with self.assertRaisesRegex(CapabilityManifestError, "semantic version"):
            validate_manifest(row)

    def test_non_idempotent_write_cannot_claim_safe_retry(self):
        row = manifest()
        row["execution"]["side_effects"] = "NON_IDEMPOTENT_WRITE"
        row["execution"]["retry_safety"] = "SAFE"
        with self.assertRaisesRegex(CapabilityManifestError, "idempotency-key"):
            validate_manifest(row)

    def test_non_idempotent_write_may_require_idempotency_key(self):
        row = manifest()
        row["execution"]["side_effects"] = "NON_IDEMPOTENT_WRITE"
        row["execution"]["retry_safety"] = "SAFE_WITH_IDEMPOTENCY_KEY"
        self.assertEqual(validate_manifest(row)["execution"]["retry_safety"],
                         "SAFE_WITH_IDEMPOTENCY_KEY")

    def test_boolean_is_not_a_resource_integer(self):
        row = manifest()
        row["resources"]["max_memory_mb"] = True
        with self.assertRaisesRegex(CapabilityManifestError, "integer"):
            validate_manifest(row)

    def test_cpu_limit_must_be_positive_and_finite_number(self):
        row = manifest()
        row["resources"]["max_cpu_cores"] = 0
        with self.assertRaisesRegex(CapabilityManifestError, "max_cpu_cores"):
            validate_manifest(row)
        row["resources"]["max_cpu_cores"] = float("inf")
        with self.assertRaisesRegex(CapabilityManifestError, "max_cpu_cores"):
            validate_manifest(row)

    def test_entrypoint_must_be_module_callable(self):
        row = manifest()
        row["runtime"]["entrypoint"] = "os.system"
        with self.assertRaisesRegex(CapabilityManifestError, "module.path:callable"):
            validate_manifest(row)

    def test_invalid_implementation_digest_rejected(self):
        row = manifest()
        row["runtime"]["implementation_digest"] = "sha256:BAD"
        with self.assertRaisesRegex(CapabilityManifestError, "sha256"):
            validate_manifest(row)

    def test_duplicate_tags_rejected(self):
        row = manifest()
        row["tags"] = ["retrieval", "retrieval"]
        with self.assertRaisesRegex(CapabilityManifestError, "duplicate tag"):
            validate_manifest(row)

    def test_duplicate_json_keys_rejected(self):
        raw = json.dumps(manifest())
        raw = raw.replace('"schema_version": "0.1.0",',
                          '"schema_version": "0.1.0", "schema_version": "0.1.0",')
        with self.assertRaisesRegex(CapabilityManifestError, "duplicate object key"):
            loads_manifest(raw)

    def test_non_finite_json_number_rejected(self):
        raw = json.dumps(manifest()).replace('"max_cpu_cores": 1', '"max_cpu_cores": NaN')
        with self.assertRaisesRegex(CapabilityManifestError, "non-finite"):
            loads_manifest(raw)

    def test_json_bytes_round_trip(self):
        raw = json.dumps(manifest(), ensure_ascii=False).encode("utf-8")
        self.assertEqual(loads_manifest(raw)["capability_id"], "knowledge.retrieve")


if __name__ == "__main__":
    unittest.main()
