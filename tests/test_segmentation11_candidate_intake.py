from __future__ import annotations

import copy
import hashlib
import json
import unittest

from experiments.segmentation11_candidate_intake import (
    CandidateIntakeError,
    SCHEMA,
    validate_candidate_intake,
)


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _bundle():
    source = "甲乙丙丁。"
    source_hash = hashlib.sha256(source.encode("utf-8")).hexdigest()
    items = [{
        "item_id": "item-01",
        "artifact_id": "source-01",
        "start": 1,
        "end": 3,
        "context_start": 0,
        "context_end": len(source),
        "inclusion_rationale": "Bounded authored Chinese example for protocol development.",
    }]
    normalized = [{
        "item_id": "item-01",
        "artifact_id": "source-01",
        "source_sha256": source_hash,
        "source_family_id": "family-authored-01",
        "lineage_status": "KNOWN",
        "raw_text": "乙丙",
        "context": source,
        "start": 1,
        "end": 3,
        "context_start": 0,
        "context_end": len(source),
    }]
    input_digest = _digest(normalized)
    outputs_a = _digest([{"item_id": "item-01", "candidate": "乙"}])
    outputs_b = _digest([{"item_id": "item-01", "candidate": "乙丙"}])
    return {
        "schema": SCHEMA,
        "source_artifacts": [{
            "artifact_id": "source-01",
            "source_text": source,
            "source_sha256": source_hash,
            "origin": "Project-authored controlled example",
            "rights_basis": "PROJECT_AUTHORED",
            "rights_evidence_ref": "project-authorship-record:seg11-test",
            "custodian_reviewed": True,
            "source_family_id": "family-authored-01",
            "lineage_status": "KNOWN",
        }],
        "items": items,
        "candidate_generators": [
            {
                "generator_id": "gen-a",
                "method_name": "raw-span-proposal",
                "version": "1",
                "code_revision": "a" * 40,
                "config_sha256": "1" * 64,
                "input_manifest_sha256": input_digest,
                "output_sha256": outputs_a,
            },
            {
                "generator_id": "gen-b",
                "method_name": "weighted-span-proposal",
                "version": "1",
                "code_revision": "b" * 40,
                "config_sha256": "2" * 64,
                "input_manifest_sha256": input_digest,
                "output_sha256": outputs_b,
            },
        ],
        "pairs": [{
            "pair_id": "pair-01",
            "item_id": "item-01",
            "candidate_a": "乙",
            "candidate_b": "乙丙",
            "generator_a_id": "gen-a",
            "generator_b_id": "gen-b",
        }],
    }


class CandidateIntakeTests(unittest.TestCase):
    def test_valid_bundle_yields_panel_ready_pair_without_claiming_truth(self):
        result = validate_candidate_intake(_bundle())
        self.assertEqual(result["paired_item_count"], 1)
        self.assertEqual(result["candidate_pairs"][0]["context"], "甲乙丙丁。")
        self.assertFalse(result["rights_claims_independently_verified"])
        self.assertFalse(result["linguistic_correctness_established"])
        self.assertFalse(result["final_heldout_accessed"])

    def test_source_byte_digest_mismatch_is_rejected(self):
        bundle = _bundle()
        bundle["source_artifacts"][0]["source_sha256"] = "0" * 64
        with self.assertRaisesRegex(CandidateIntakeError, "source artifact digest"):
            validate_candidate_intake(bundle)

    def test_unreviewed_or_unknown_rights_are_rejected(self):
        for field, value in (("custodian_reviewed", False), ("rights_basis", "UNKNOWN")):
            bundle = _bundle()
            bundle["source_artifacts"][0][field] = value
            with self.subTest(field=field), self.assertRaises(CandidateIntakeError):
                validate_candidate_intake(bundle)

    def test_boolean_is_not_accepted_as_unicode_offset(self):
        bundle = _bundle()
        bundle["items"][0]["start"] = True
        with self.assertRaisesRegex(CandidateIntakeError, "offsets must be integers"):
            validate_candidate_intake(bundle)

    def test_context_window_must_contain_source_item(self):
        bundle = _bundle()
        bundle["items"][0]["context_end"] = 2
        with self.assertRaisesRegex(CandidateIntakeError, "out of range or unordered"):
            validate_candidate_intake(bundle)

    def test_generator_input_manifest_must_be_identical(self):
        bundle = _bundle()
        bundle["candidate_generators"][1]["input_manifest_sha256"] = "f" * 64
        with self.assertRaisesRegex(CandidateIntakeError, "identical frozen input"):
            validate_candidate_intake(bundle)

    def test_candidate_output_digest_detects_changed_output(self):
        bundle = _bundle()
        bundle["pairs"][0]["candidate_a"] = "乙丙"
        with self.assertRaisesRegex(CandidateIntakeError, "output digest mismatch"):
            validate_candidate_intake(bundle)

    def test_candidate_not_present_in_source_item_is_rejected(self):
        bundle = _bundle()
        bundle["pairs"][0]["candidate_a"] = "不存在"
        with self.assertRaisesRegex(CandidateIntakeError, "exact substring"):
            validate_candidate_intake(bundle)

    def test_same_generator_cannot_fill_both_sides(self):
        bundle = _bundle()
        bundle["pairs"][0]["generator_b_id"] = "gen-a"
        with self.assertRaisesRegex(CandidateIntakeError, "two distinct registered generators"):
            validate_candidate_intake(bundle)

    def test_identical_code_and_configuration_is_not_a_b_comparison(self):
        bundle = _bundle()
        bundle["candidate_generators"][1]["code_revision"] = "a" * 40
        bundle["candidate_generators"][1]["config_sha256"] = "1" * 64
        with self.assertRaisesRegex(CandidateIntakeError, "same code/configuration"):
            validate_candidate_intake(bundle)

    def test_duplicate_item_pair_is_rejected(self):
        bundle = _bundle()
        bundle["pairs"].append(copy.deepcopy(bundle["pairs"][0]))
        with self.assertRaisesRegex(CandidateIntakeError, "unique"):
            validate_candidate_intake(bundle)


    def test_exact_source_whitespace_is_preserved(self):
        bundle = _bundle()
        source = " 甲乙丙丁。\\n"
        artifact = bundle["source_artifacts"][0]
        artifact["source_text"] = source
        artifact["source_sha256"] = hashlib.sha256(source.encode("utf-8")).hexdigest()
        bundle["items"][0]["start"] = 2
        bundle["items"][0]["end"] = 4
        bundle["items"][0]["context_start"] = 0
        bundle["items"][0]["context_end"] = len(source)
        normalized = [{
            "item_id": "item-01",
            "artifact_id": "source-01",
            "source_sha256": artifact["source_sha256"],
            "source_family_id": "family-authored-01",
            "lineage_status": "KNOWN",
            "raw_text": "乙丙",
            "context": source,
            "start": 2,
            "end": 4,
            "context_start": 0,
            "context_end": len(source),
        }]
        input_digest = _digest(normalized)
        for generator in bundle["candidate_generators"]:
            generator["input_manifest_sha256"] = input_digest
        result = validate_candidate_intake(bundle)
        self.assertEqual(result["candidate_pairs"][0]["context"], source)

    def test_unknown_lineage_is_reported_not_silently_counted_as_independent(self):
        bundle = _bundle()
        bundle["source_artifacts"][0]["lineage_status"] = "UNKNOWN"
        bundle["source_artifacts"][0]["source_family_id"] = "UNKNOWN"
        artifact = bundle["source_artifacts"][0]
        item = bundle["items"][0]
        source = artifact["source_text"]
        normalized = [{
            "item_id": item["item_id"],
            "artifact_id": item["artifact_id"],
            "source_sha256": artifact["source_sha256"],
            "source_family_id": "UNKNOWN",
            "lineage_status": "UNKNOWN",
            "raw_text": source[item["start"]:item["end"]],
            "context": source[item["context_start"]:item["context_end"]],
            "start": item["start"],
            "end": item["end"],
            "context_start": item["context_start"],
            "context_end": item["context_end"],
        }]
        input_digest = _digest(normalized)
        for generator in bundle["candidate_generators"]:
            generator["input_manifest_sha256"] = input_digest
        result = validate_candidate_intake(bundle)
        self.assertEqual(result["unknown_lineage_item_count"], 1)
        self.assertEqual(result["source_family_count"], 0)


if __name__ == "__main__":
    unittest.main()
