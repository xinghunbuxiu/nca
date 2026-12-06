from __future__ import annotations
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from generate_segmentation11_p1_fixtures import build as build_fixture_manifest
from segmentation11_p1_package import build
from segmentation11_p1_intake import accept, SUBMISSION_SCHEMA
from segmentation11_p1_run_lifecycle import initialize_run, lifecycle_lock


class P1AppendOnlyIntakeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package, cls.key = build(build_fixture_manifest())

    def submission_bytes(self, sid="blind-001", package=None):
        package = package or self.package
        payload = {
            "schema_version": SUBMISSION_SCHEMA,
            "submission_id": sid,
            "task_package_sha256": package["package_sha256"],
            "responses": [],
        }
        return json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")

    def test_intake_preserves_exact_bytes_and_emits_digest_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "intake"
            raw = self.submission_bytes()
            receipt = accept(self.package, raw, store)
            saved = store / "blind-001" / "submission.json"
            self.assertEqual(saved.read_bytes(), raw)
            self.assertEqual(receipt["raw_submission_sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(receipt["evaluation_status"], "NOT_EVALUATED")
            self.assertEqual(receipt["timestamp_trust"], "HOST_REPORTED_NOT_INDEPENDENTLY_ATTESTED")

    def test_duplicate_submission_id_is_rejected_without_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "intake"
            raw = self.submission_bytes()
            accept(self.package, raw, store)
            with self.assertRaises(FileExistsError):
                accept(self.package, self.submission_bytes(), store)
            self.assertEqual((store / "blind-001" / "submission.json").read_bytes(), raw)

    def test_wrong_package_binding_is_rejected_before_storage(self):
        with tempfile.TemporaryDirectory() as td:
            raw = json.loads(self.submission_bytes())
            raw["task_package_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "different candidate package"):
                accept(self.package, json.dumps(raw).encode(), Path(td) / "store")
            self.assertFalse((Path(td) / "store").exists())

    def test_path_traversal_submission_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(ValueError, "safe non-empty identifier"):
                accept(self.package, self.submission_bytes("../escape"), Path(td) / "store")

    def test_extra_envelope_fields_are_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            payload = json.loads(self.submission_bytes())
            payload["answer_key"] = "must-not-be-submitted"
            with self.assertRaisesRegex(ValueError, "missing or extra fields"):
                accept(self.package, json.dumps(payload).encode(), Path(td) / "store")

    def test_invalid_utf8_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(ValueError, "strict UTF-8 JSON"):
                accept(self.package, b"\xff", Path(td) / "store")



    def test_intake_fails_closed_when_run_lifecycle_lock_is_held(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run = initialize_run("pilot-lock", self.package["package_sha256"], root / "runs")
            store = root / "intake"
            with lifecycle_lock(run):
                with self.assertRaisesRegex(ValueError, "lock is held or stale"):
                    accept(self.package, self.submission_bytes(), store, run)
            self.assertFalse(store.exists())
            self.assertFalse((run / ".lifecycle.lock").exists())


    def test_intake_fsync_failure_preserves_run_lock_and_partial_evidence(self):
        from unittest.mock import patch
        import segmentation11_p1_intake as intake_module
        import segmentation11_p1_run_lifecycle as lifecycle
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run = initialize_run("pilot-intake-fsync", self.package["package_sha256"], root / "runs")
            store = root / "intake"
            real_fsync_file = intake_module._fsync_file

            def fail_raw_submission(fd, artifact):
                if artifact == "raw submission":
                    raise lifecycle.DurabilityError("injected raw submission fsync failure")
                return real_fsync_file(fd, artifact)

            with patch.object(intake_module, "_fsync_file", side_effect=fail_raw_submission):
                with self.assertRaisesRegex(lifecycle.DurabilityError, "raw submission fsync failure"):
                    accept(self.package, self.submission_bytes("intake-fsync-candidate"), store, run)

            submission_dir = store / "intake-fsync-candidate"
            self.assertTrue((run / ".lifecycle.lock").exists())
            self.assertTrue((submission_dir / "submission.json").is_file())
            self.assertFalse((submission_dir / "receipt.json").exists())
            with self.assertRaisesRegex(ValueError, "lock is held or stale"):
                accept(self.package, self.submission_bytes("second-candidate"), store, run)

    def test_successful_intake_fsyncs_raw_receipt_and_directories(self):
        from unittest.mock import patch
        import segmentation11_p1_intake as intake_module
        import segmentation11_p1_run_lifecycle as lifecycle
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run = initialize_run("pilot-intake-fsync-ok", self.package["package_sha256"], root / "runs")
            store = root / "intake"
            file_artifacts = []
            synced_directories = []
            real_fsync_file = intake_module._fsync_file
            real_fsync_directory = intake_module._fsync_directory

            def track_file(fd, artifact):
                file_artifacts.append(artifact)
                return real_fsync_file(fd, artifact)

            def track_directory(path):
                synced_directories.append(Path(path))
                return real_fsync_directory(path)

            with patch.object(intake_module, "_fsync_file", side_effect=track_file), \
                 patch.object(intake_module, "_fsync_directory", side_effect=track_directory):
                accept(self.package, self.submission_bytes("intake-fsync-ok"), store, run)

            self.assertIn("raw submission", file_artifacts)
            self.assertIn("intake receipt", file_artifacts)
            self.assertIn(store, synced_directories)
            self.assertIn(store / "intake-fsync-ok", synced_directories)

if __name__ == "__main__":
    unittest.main()
