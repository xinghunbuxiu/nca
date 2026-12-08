from __future__ import annotations
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "experiments" / "generate_segmentation11_p1_fixtures.py"
sys.path.insert(0, str(ROOT / "experiments"))
from segmentation11_p1_evaluator import evaluate, occurrences, COORD, SCHEMA


class P1IndependentEvaluatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name) / "manifest.json"
        subprocess.run([sys.executable, str(GEN), "--write", str(cls.path)], check=True, capture_output=True, text=True)
        cls.manifest = json.loads(cls.path.read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def submission(self):
        responses = []
        for item in self.manifest["items"]:
            offsets = occurrences(item["source_text"], item["excerpt_text"])
            cls = "absent" if not offsets else "unique" if len(offsets) == 1 else "repeated"
            responses.append({
                "task_id": item["item_id"],
                "source_sha256": item["raw_source_sha256"],
                "coordinate_system": COORD,
                "occurrence_class": cls,
                "offsets": offsets,
                "spans": [{"start": n, "end": n + len(item["excerpt_text"]), "text": item["excerpt_text"]} for n in offsets],
            })
        return {"schema_version": SCHEMA, "submission_id": "candidate-test-001", "responses": responses}

    def outcomes(self, submission):
        return {x["task_id"]: x["outcome"] for x in evaluate(self.manifest, submission)["task_outcomes"]}

    def test_all_nine_correct_responses_are_exact_matches(self):
        report = evaluate(self.manifest, self.submission())
        self.assertEqual(len(report["task_outcomes"]), 9)
        self.assertTrue(all(x["outcome"] == "EXACT_MATCH" for x in report["task_outcomes"]))
        self.assertEqual(report["qualification_status"], "NOT_ASSIGNED")

    def test_wrong_offset_after_astral_character_is_rejected(self):
        s = self.submission()
        row = next(x for x in s["responses"] if x["task_id"] == "astral")
        row["offsets"] = [row["offsets"][0] + 1]
        self.assertEqual(self.outcomes(s)["astral"], "WRONG_OFFSETS")

    def test_unicode_normalized_excerpt_does_not_match_exact_source(self):
        s = self.submission()
        row = next(x for x in s["responses"] if x["task_id"] == "combining")
        row["spans"][0]["text"] = "Café"
        self.assertEqual(self.outcomes(s)["combining"], "WRONG_SPANS")

    def test_wrong_occurrence_class_is_distinct(self):
        s = self.submission()
        row = next(x for x in s["responses"] if x["task_id"] == "en_repeated")
        row["occurrence_class"] = "unique"
        self.assertEqual(self.outcomes(s)["en_repeated"], "WRONG_OCCURRENCE_CLASS")

    def test_omitted_repeated_occurrence_is_wrong_offsets(self):
        s = self.submission()
        row = next(x for x in s["responses"] if x["task_id"] == "en_repeated")
        row["offsets"] = row["offsets"][:-1]
        self.assertEqual(self.outcomes(s)["en_repeated"], "WRONG_OFFSETS")

    def test_fabricated_extra_offset_is_wrong_offsets(self):
        s = self.submission()
        row = next(x for x in s["responses"] if x["task_id"] == "en_unique")
        row["offsets"] = row["offsets"] + [999]
        self.assertEqual(self.outcomes(s)["en_unique"], "WRONG_OFFSETS")

    def test_source_digest_substitution_is_distinct(self):
        s = self.submission()
        s["responses"][0]["source_sha256"] = "0" * 64
        self.assertEqual(self.outcomes(s)[s["responses"][0]["task_id"]], "SOURCE_DIGEST_MISMATCH")

    def test_duplicate_response_is_not_first_or_last_wins(self):
        s = self.submission()
        s["responses"].append(copy.deepcopy(s["responses"][0]))
        first_id = s["responses"][0]["task_id"]
        self.assertEqual(self.outcomes(s)[first_id], "DUPLICATE_RESPONSE")

    def test_missing_response_is_distinct(self):
        s = self.submission()
        missing_id = s["responses"].pop()["task_id"]
        self.assertEqual(self.outcomes(s)[missing_id], "MISSING_RESPONSE")

    def test_unknown_task_id_is_reported_separately(self):
        s = self.submission()
        row = copy.deepcopy(s["responses"][0])
        row["task_id"] = "not-in-manifest"
        s["responses"].append(row)
        report = evaluate(self.manifest, s)
        self.assertEqual(report["unknown_responses"][0]["outcome"], "UNKNOWN_TASK_ID")

    def test_boolean_offset_is_malformed_not_integer_one(self):
        s = self.submission()
        s["responses"][0]["offsets"] = [True]
        self.assertEqual(self.outcomes(s)[s["responses"][0]["task_id"]], "MALFORMED_RESPONSE")

    def test_extra_response_key_is_malformed(self):
        s = self.submission()
        s["responses"][0]["unexpected"] = "not allowed"
        self.assertEqual(self.outcomes(s)[s["responses"][0]["task_id"]], "MALFORMED_RESPONSE")

    def test_duplicate_manifest_task_ids_are_rejected(self):
        m = copy.deepcopy(self.manifest)
        m["items"].append(copy.deepcopy(m["items"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate manifest"):
            evaluate(m, self.submission())


if __name__ == "__main__":
    unittest.main()
