from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "experiments" / "chinese_task_understanding_v1.draft.json"
EVALUATOR = ROOT / "experiments" / "evaluate_chinese_task_understanding_baseline.py"


class ChineseTaskUnderstandingBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(DATASET.read_text(encoding="utf-8"))
        spec = importlib.util.spec_from_file_location("chinese_task_baseline", EVALUATOR)
        cls.module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(cls.module)

    def test_dataset_has_forty_unique_prompts_and_is_not_frozen(self):
        self.assertEqual(self.payload["sample_count"], 40)
        self.assertEqual(len(self.payload["samples"]), 40)
        ids = [item["id"] for item in self.payload["samples"]]
        self.assertEqual(len(set(ids)), 40)
        self.assertEqual(
            self.payload["freeze_status"],
            "NOT_FROZEN_PENDING_INDEPENDENT_REVIEW",
        )

    def test_reference_schema_and_label_vocabulary_are_consistent(self):
        speech_acts = {"QUESTION", "INSTRUCTION", "REQUEST_CLARIFICATION", "OTHER"}
        task_types = {
            "RECALL", "IDENTIFY", "SELECT", "LIST", "CLASSIFY", "EXPLAIN",
            "COMPARE", "TRANSFORM", "APPLY", "MULTIMODAL", "UNKNOWN",
        }
        statuses = {"UNDERSTOOD", "PARTIAL", "AMBIGUOUS", "UNSUPPORTED"}
        required = {
            "speech_act", "task_type", "target", "operation", "constraints",
            "referents", "understanding_status", "clarification_question",
            "requires_external_input",
        }
        for sample in self.payload["samples"]:
            reference = sample["reference"]
            self.assertTrue(required.issubset(reference))
            self.assertIn(reference["speech_act"], speech_acts)
            self.assertIn(reference["task_type"], task_types)
            self.assertIn(reference["understanding_status"], statuses)
            self.assertIsInstance(reference["referents"], list)
            self.assertIsInstance(reference["requires_external_input"], bool)
            self.assertTrue(sample["prompt"].strip())
            self.assertIsNone(
                re.search(r"[\u0400-\u04FF]", sample["prompt"]),
                f"unexpected Cyrillic text in {sample['id']}",
            )
            self.assertEqual(sample["annotation_status"], "provisional_review_required")

    def test_coverage_spans_multiple_task_types_and_domains(self):
        samples = self.payload["samples"]
        task_types = {item["reference"]["task_type"] for item in samples}
        domains = {item["domain"] for item in samples}
        self.assertGreaterEqual(len(task_types), 9)
        self.assertGreaterEqual(len(domains), 5)
        self.assertTrue(any(item["reference"]["requires_external_input"] for item in samples))
        self.assertTrue(any(item["reference"]["understanding_status"] == "AMBIGUOUS" for item in samples))

    def test_baseline_only_reports_coarse_binary_intent(self):
        result = self.module.evaluate(DATASET)
        self.assertEqual(result["sample_count"], 40)
        self.assertEqual(sum(result["confusion_matrix"].values()), 40)
        self.assertEqual(
            result["scope"]["scored"],
            ["binary QUESTION vs NON_QUESTION only", "error slices by task_type and domain"],
        )
        self.assertFalse(result["scope"]["general_understanding_claim_permitted"])
        self.assertIn("task_type", result["scope"]["not_scored"])
        self.assertEqual(sum(item["sample_count"] for item in result["by_task_type"].values()), 40)
        self.assertEqual(sum(item["sample_count"] for item in result["by_domain"].values()), 40)
        self.assertTrue(result["by_task_type"])
        self.assertTrue(result["by_domain"])


if __name__ == "__main__":
    unittest.main()
