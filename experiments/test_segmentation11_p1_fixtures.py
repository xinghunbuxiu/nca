from __future__ import annotations
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = ROOT / "experiments" / "generate_segmentation11_p1_fixtures.py"

def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="strict")).hexdigest()

def find_all(source: str, excerpt: str) -> list[int]:
    result, start = [], 0
    while True:
        pos = source.find(excerpt, start)
        if pos < 0:
            return result
        result.append(pos)
        start = pos + 1

def validate_item(item: dict) -> None:
    source = item["source_text"]
    excerpt = item["excerpt_text"]
    raw = source.encode("utf-8", errors="strict")
    if hashlib.sha256(raw).hexdigest() != item["raw_source_sha256"]:
        raise ValueError("raw source digest mismatch")
    if sha(source) != item["decoded_text_sha256"]:
        raise ValueError("decoded text digest mismatch")
    if sha(excerpt) != item["excerpt_sha256"]:
        raise ValueError("excerpt digest mismatch")
    if item["coordinate_system"] != "UNICODE_CODE_POINT_ZERO_BASED_HALF_OPEN":
        raise ValueError("unsupported coordinate system")
    expected = find_all(source, excerpt)
    if expected != item["expected_codepoint_offsets"]:
        raise ValueError("occurrence offsets mismatch")
    cls = "absent" if not expected else ("unique" if len(expected) == 1 else "repeated")
    if cls != item["occurrence_class"]:
        raise ValueError("occurrence class mismatch")
    for start in expected:
        if source[start:start + len(excerpt)] != excerpt:
            raise ValueError("span slice mismatch")

class P1SyntheticFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.fixture_path = Path(cls.tmp.name) / "fixtures.json"
        subprocess.run([sys.executable, str(GENERATOR), "--write", str(cls.fixture_path)], check=True)
        cls.payload = json.loads(cls.fixture_path.read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_fixture_count_and_scope(self):
        self.assertEqual(len(self.payload["items"]), 9)
        self.assertEqual(self.payload["evidence_class"], "SYNTHETIC_FIXTURE")
        self.assertIn("only", self.payload["claim_scope"])

    def test_all_fixtures_validate(self):
        for item in self.payload["items"]:
            with self.subTest(item=item["item_id"]):
                validate_item(item)

    def test_generator_is_byte_deterministic(self):
        again = subprocess.check_output([sys.executable, str(GENERATOR), "--write", str(self.fixture_path)])
        self.assertIn(b"wrote 9", again)
        second = self.fixture_path.read_bytes()
        first_payload = json.dumps(self.payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        self.assertEqual(second, first_payload.encode("utf-8"))

    def test_detects_wrong_offset(self):
        item = copy.deepcopy(self.payload["items"][0])
        item["expected_codepoint_offsets"] = [item["expected_codepoint_offsets"][0] + 1]
        with self.assertRaisesRegex(ValueError, "offsets"):
            validate_item(item)

    def test_detects_wrong_occurrence_class(self):
        item = copy.deepcopy(self.payload["items"][2])
        item["occurrence_class"] = "unique"
        with self.assertRaisesRegex(ValueError, "class"):
            validate_item(item)

    def test_detects_normalized_or_mutated_source(self):
        item = copy.deepcopy(self.payload["items"][5])
        item["source_text"] = item["source_text"].replace("\u0301", "")
        with self.assertRaisesRegex(ValueError, "digest"):
            validate_item(item)

    def test_detects_wrong_digest(self):
        item = copy.deepcopy(self.payload["items"][1])
        item["raw_source_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "raw source digest"):
            validate_item(item)

    def test_combining_and_astral_offsets_are_code_points(self):
        items = {x["item_id"]: x for x in self.payload["items"]}
        self.assertEqual(items["combining"]["expected_codepoint_offsets"], [0])
        astral = items["astral"]
        self.assertEqual(astral["source_text"][astral["expected_codepoint_offsets"][0]:
                         astral["expected_codepoint_offsets"][0] + len(astral["excerpt_text"])],
                         astral["excerpt_text"])

    def test_overlapping_occurrences_are_counted(self):
        item = next(x for x in self.payload["items"] if x["item_id"] == "overlap")
        self.assertEqual(item["expected_codepoint_offsets"], [0, 2])
        self.assertEqual(item["occurrence_class"], "repeated")

if __name__ == "__main__":
    unittest.main()
