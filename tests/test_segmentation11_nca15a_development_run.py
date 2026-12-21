import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from experiments.run_segmentation11_nca15a_development_diagnostic import run_development_diagnostic


class Segmentation11Nca15aDevelopmentRunTests(unittest.TestCase):
    def _write_corpus(self, directory, rows, suffix="\n"):
        path = Path(directory) / "corpus.jsonl"
        payload = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        path.write_text(payload + suffix if suffix != "\n" else payload, encoding="utf-8", newline="")
        return path, payload.encode("utf-8")

    def _row(self, oid, split, sentence, **extra):
        return {
            "id": oid,
            "split": split,
            "sentence": sentence,
            "source": "NCA-1.5a authored evaluation example",
            "rights": "Original project-authored example; no external text copied",
            **extra,
        }

    def test_runs_common_input_methods_on_train_test_split(self):
        rows = [
            self._row("tr1", "train", "山海风来到海边"),
            self._row("tr2", "train", "山海风吹过山谷"),
            self._row("tr3", "train", "远处山海风记录远方"),
            self._row("te1", "test", "山海风来到远方"),
            self._row("te2", "test", "听说山海风吹过山谷"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path, raw = self._write_corpus(directory, rows)
            result = run_development_diagnostic(path)
        self.assertEqual(result["corpus"]["sha256_exact_bytes"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["corpus"]["training_observation_count"], 3)
        self.assertEqual(result["corpus"]["target_observation_count"], 2)
        self.assertTrue(result["diagnostic"]["comparison"]["same_exact_input_manifest"])
        self.assertFalse(result["study_scope"]["p2_eligible"])
        summary = result["console_summary"]
        self.assertEqual(summary["target_count"], 2)
        self.assertEqual(sum(summary["inventory_status_counts"].values()), 2)
        self.assertEqual(set(summary["method_totals"]), {"A", "B"})
        self.assertEqual(len(summary["per_target"]), 2)
        self.assertEqual(
            summary["total_symmetric_difference_spans"],
            sum(row["symmetric_difference_span_count"] for row in result["diagnostic"]["comparison"]["per_target_span_diagnostics"].values()),
        )

    def test_gold_annotations_are_not_exposed_in_output(self):
        rows = [
            self._row("tr1", "train", "山海风来到海边", gold_fact={"secret": "DO_NOT_LEAK"}, gold_status="PARSED"),
            self._row("tr2", "train", "山海风吹过山谷", gold_fact={"secret": "DO_NOT_LEAK"}, gold_status="PARSED"),
            self._row("te1", "test", "远处山海风记录远方", gold_fact={"secret": "DO_NOT_LEAK"}, gold_status="UNSUPPORTED"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path, _ = self._write_corpus(directory, rows)
            result = run_development_diagnostic(path)
        serialized = json.dumps(result, ensure_ascii=False)
        self.assertNotIn("DO_NOT_LEAK", serialized)
        self.assertNotIn("gold_status", serialized)
        self.assertFalse(result["study_scope"]["gold_labels_used"])

    def test_rejects_non_project_authored_or_unclear_rights(self):
        rows = [
            self._row("tr1", "train", "山海风来到海边"),
            self._row("te1", "test", "山海风吹过山谷", rights="Unknown"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path, _ = self._write_corpus(directory, rows)
            with self.assertRaisesRegex(ValueError, "rights declaration"):
                run_development_diagnostic(path)

    def test_rejects_duplicate_ids_and_missing_split(self):
        duplicate_rows = [
            self._row("same", "train", "山海风来到海边"),
            self._row("same", "test", "山海风吹过山谷"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path, _ = self._write_corpus(directory, duplicate_rows)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                run_development_diagnostic(path)

        train_only = [self._row("tr1", "train", "山海风来到海边")]
        with tempfile.TemporaryDirectory() as directory:
            path, _ = self._write_corpus(directory, train_only)
            with self.assertRaisesRegex(ValueError, "non-empty train and test"):
                run_development_diagnostic(path)


if __name__ == "__main__":
    unittest.main()
