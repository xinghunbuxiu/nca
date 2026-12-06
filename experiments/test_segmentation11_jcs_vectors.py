import hashlib
import json
import pathlib
import struct
import subprocess
import unittest

import rfc8785

FIXTURE_DIR = pathlib.Path(__file__).resolve().parents[0] / "NCA-3.0-LEXICON-02/fixtures/segmentation11"
FIXTURE = FIXTURE_DIR / "NCA-JCS-SEG11-GOLDEN-VECTORS-01.json"
UPSTREAM_FIXTURE = FIXTURE_DIR / "NCA-SEG11-UPSTREAM-CORPUS-01.json"
APPENDIX_B_FIXTURE = FIXTURE_DIR / "NCA-SEG11-RFC8785-APPENDIX-B-01.json"


def reject_constant(value):
    raise ValueError(f"non-finite JSON number: {value}")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate object key: {key}")
        result[key] = value
    return result


def reject_invalid_unicode(value):
    if isinstance(value, str):
        value.encode("utf-8", errors="strict")
    elif isinstance(value, list):
        for item in value:
            reject_invalid_unicode(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            reject_invalid_unicode(key)
            reject_invalid_unicode(item)


def reject_unsafe_integers(value):
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, int) and abs(value) > 9007199254740991:
        raise ValueError("integer outside IEEE-754 safe range")
    if isinstance(value, list):
        for item in value:
            reject_unsafe_integers(item)
    elif isinstance(value, dict):
        for item in value.values():
            reject_unsafe_integers(item)


def strict_loads(text):
    value = json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)
    reject_invalid_unicode(value)
    reject_unsafe_integers(value)
    return value


class Segmentation11JCSGoldenVectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_positive_vectors_exact_bytes_and_digest(self):
        for vector in self.fixture["vectors"]:
            with self.subTest(vector=vector["id"]):
                value = strict_loads(vector["input_json"])
                actual = rfc8785.dumps(value)
                expected = vector["canonical_json"].encode("utf-8")
                self.assertEqual(actual, expected)
                self.assertEqual(hashlib.sha256(actual).hexdigest(), vector["sha256"])

    def test_raw_source_exact_utf8_digests(self):
        for case in self.fixture["raw_source_digest_cases"]:
            with self.subTest(case=case["id"]):
                raw = case["text"].encode("utf-8")
                self.assertEqual(raw.hex(), case["utf8_hex"])
                self.assertEqual(hashlib.sha256(raw).hexdigest(), case["sha256"])

    def test_pinned_upstream_corpus(self):
        corpus = json.loads(UPSTREAM_FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(corpus["upstream_commit"], "32a48195b9b20fe67b1795e39e4509f14d860b45")
        for case in corpus["cases"]:
            with self.subTest(case=case["id"]):
                value = json.loads(case["input_json"], object_pairs_hook=unique_object)
                actual = rfc8785.dumps(value)
                self.assertEqual(actual, case["canonical_json"].encode("utf-8"))

    def test_rfc8785_appendix_b_binary64_samples(self):
        corpus = json.loads(APPENDIX_B_FIXTURE.read_text(encoding="utf-8"))
        for sample in corpus["samples"]:
            with self.subTest(ieee754=sample["ieee754"], comment=sample["comment"]):
                value = struct.unpack(">d", bytes.fromhex(sample["ieee754"]))[0]
                if sample["expected_error"]:
                    with self.assertRaises(rfc8785.CanonicalizationError):
                        rfc8785.dumps(value)
                else:
                    actual = rfc8785.dumps(value).decode("utf-8")
                    self.assertEqual(actual, sample["expected"])

    def test_invalid_inputs_rejected(self):
        for case in self.fixture["invalid_inputs"]:
            with self.subTest(case=case["id"]):
                with self.assertRaises((ValueError, UnicodeError, rfc8785.CanonicalizationError)):
                    strict_loads(case["json_text"])


    def test_deterministic_binary64_cross_runtime_differential(self):
        # xorshift64*: fixed seed and recurrence make the corpus reproducible.
        mask = (1 << 64) - 1
        state = 0x4E43415345473131
        words = []
        while len(words) < 10000:
            state ^= state >> 12
            state ^= (state << 25) & mask
            state ^= state >> 27
            state &= mask
            word = (state * 0x2545F4914F6CDD1D) & mask
            if ((word >> 52) & 0x7FF) == 0x7FF:
                continue
            words.append(word.to_bytes(8, "big").hex())

        python_tokens = [
            rfc8785.dumps(struct.unpack(">d", bytes.fromhex(word))[0]).decode("utf-8")
            for word in words
        ]
        node_script = pathlib.Path(__file__).resolve().parent / "segmentation11_jcs_binary64_diff.mjs"
        completed = subprocess.run(
            ["node", str(node_script)],
            input="\\n".join(words) + "\\n",
            text=True,
            capture_output=True,
            check=True,
        )
        node_tokens = json.loads(completed.stdout)
        self.assertEqual(len(node_tokens), 10000)
        self.assertEqual(node_tokens, python_tokens)

        input_digest = hashlib.sha256("\\n".join(words).encode("ascii")).hexdigest()
        output_digest = hashlib.sha256("\\n".join(python_tokens).encode("ascii")).hexdigest()
        print(json.dumps({
            "seed": "0x4E43415345473131",
            "generator": "xorshift64star",
            "finite_binary64_samples": len(words),
            "input_words_sha256": input_digest,
            "canonical_tokens_sha256": output_digest,
            "cross_runtime_exact_match": True,
        }, sort_keys=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
