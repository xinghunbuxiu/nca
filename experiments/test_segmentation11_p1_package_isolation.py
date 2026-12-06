from __future__ import annotations
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from generate_segmentation11_p1_fixtures import build as build_fixture_manifest
from segmentation11_p1_package import build, PACKAGE_SCHEMA, KEY_SCHEMA
from segmentation11_p1_package_evaluator import evaluate_package, SUBMISSION_SCHEMA


class P1CandidatePackageIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package, cls.key = build(build_fixture_manifest())

    def submission(self, package=None):
        package = package or self.package
        responses = []
        for task, answer in zip(package["tasks"], self.key["records"]):
            excerpt = task["excerpt_text"]
            offsets = answer["offsets"]
            responses.append({
                "task_id": task["task_id"],
                "source_sha256": task["source_sha256"],
                "coordinate_system": task["coordinate_system"],
                "occurrence_class": answer["occurrence_class"],
                "offsets": list(offsets),
                "spans": [{"start": n, "end": n + len(excerpt), "text": excerpt} for n in offsets],
            })
        return {
            "schema_version": SUBMISSION_SCHEMA,
            "submission_id": "blind-candidate-submission-001",
            "task_package_sha256": package["package_sha256"],
            "responses": responses,
        }

    def test_public_package_contains_no_answer_fields(self):
        self.assertEqual(self.package["schema_version"], PACKAGE_SCHEMA)
        for task in self.package["tasks"]:
            self.assertNotIn("expected_codepoint_offsets", task)
            self.assertNotIn("occurrence_class", task)
            self.assertNotIn("offsets", task)
        self.assertEqual(self.key["schema_version"], KEY_SCHEMA)

    def test_correct_submission_matches_all_nine_sealed_answers(self):
        report = evaluate_package(self.package, self.key, self.submission())
        self.assertEqual(len(report["task_outcomes"]), 9)
        self.assertTrue(all(x["outcome"] == "EXACT_MATCH" for x in report["task_outcomes"]))
        self.assertEqual(report["task_package_sha256"], self.package["package_sha256"])
        self.assertEqual(report["qualification_status"], "NOT_ASSIGNED")

    def test_package_digest_detects_public_task_mutation(self):
        package = copy.deepcopy(self.package)
        package["tasks"][0]["source_text"] += "tampered"
        with self.assertRaisesRegex(ValueError, "package digest mismatch"):
            evaluate_package(package, self.key, self.submission())

    def test_answer_key_is_bound_to_exact_package_digest(self):
        key = copy.deepcopy(self.key)
        key["task_package_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "not bound"):
            evaluate_package(self.package, key, self.submission())

    def test_answer_key_tampering_is_detected_by_recomputation(self):
        key = copy.deepcopy(self.key)
        key["records"][0]["offsets"].append(999)
        with self.assertRaisesRegex(ValueError, "sealed answer key disagrees"):
            evaluate_package(self.package, key, self.submission())

    def test_submission_from_another_package_is_rejected(self):
        submission = self.submission()
        submission["task_package_sha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "different task package"):
            evaluate_package(self.package, self.key, submission)

    def test_candidate_package_does_not_disclose_sealed_answer_key(self):
        public_json = json.dumps(self.package, ensure_ascii=False)
        self.assertNotIn("expected_codepoint_offsets", public_json)
        self.assertNotIn('"occurrence_class"', public_json)
        self.assertNotIn('"offsets"', public_json)

    def test_duplicate_task_id_in_candidate_package_is_rejected(self):
        package = copy.deepcopy(self.package)
        package["tasks"].append(copy.deepcopy(package["tasks"][0]))
        # Recompute outer digest to isolate semantic duplicate-ID validation.
        from segmentation11_p1_package import digest
        core = {k: v for k, v in package.items() if k != "package_sha256"}
        package["package_sha256"] = digest(core)
        key = copy.deepcopy(self.key)
        key["task_package_sha256"] = package["package_sha256"]
        key["records"].append(copy.deepcopy(key["records"][0]))
        with self.assertRaisesRegex(ValueError, "task order/identity mismatch"):
            evaluate_package(package, key, self.submission(package))


if __name__ == "__main__":
    unittest.main()
