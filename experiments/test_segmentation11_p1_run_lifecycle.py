from __future__ import annotations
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
from segmentation11_p1_run_lifecycle import (
    initialize_run, freeze_run, unseal_for_evaluator_legacy, assert_intake_open,
    _load_events, lifecycle_lock,
)
from experiments.segmentation11_reference_panel import (
    prepare_panel, make_submission, evaluate_panel, DurableReferencePanelLedger,
)
from experiments.segmentation11_candidate_comparison import (
    prepare_candidate_comparison, record_candidate_comparison_prepared,
    evaluate_candidate_comparison,
)


class P1RunLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package, cls.key = build(build_fixture_manifest())

    def submission(self, sid="candidate-01"):
        return json.dumps({
            "schema_version": SUBMISSION_SCHEMA,
            "submission_id": sid,
            "task_package_sha256": self.package["package_sha256"],
            "responses": [],
        }, ensure_ascii=False, sort_keys=True).encode("utf-8")

    def setup_run(self, root):
        run_root = root / "runs"
        intake = root / "intake"
        run = initialize_run("pilot-01", self.package["package_sha256"], run_root)
        accept(self.package, self.submission(), intake, run)
        return run_root, intake, run

    def test_freeze_binds_submission_and_receipt_digests_then_unseals(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, run = self.setup_run(root)
            frozen = freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)
            item = frozen["manifest"]["submissions"][0]
            self.assertEqual(item["submission_id"], "candidate-01")
            self.assertEqual(item["raw_submission_sha256"], frozen["manifest"]["submissions"][0]["raw_submission_sha256"])
            event = unseal_for_evaluator_legacy("pilot-01", frozen["manifest"]["manifest_sha256"], run_root, intake, "evaluator-A")
            self.assertEqual(event["event_type"], "EVALUATOR_UNSEALED")
            self.assertEqual([e["event_type"] for e in _load_events(run)], ["RUN_OPENED", "RUN_FROZEN", "EVALUATOR_UNSEALED"])

    def test_intake_after_freeze_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, run = self.setup_run(root)
            freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)
            with self.assertRaisesRegex(ValueError, "intake is closed"):
                accept(self.package, self.submission("candidate-02"), intake, run)

    def test_duplicate_freeze_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            run_root, intake, _ = self.setup_run(Path(td))
            freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)
            with self.assertRaisesRegex(ValueError, "already frozen"):
                freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)

    def test_unseal_before_freeze_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            run_root = Path(td) / "runs"
            initialize_run("pilot-01", self.package["package_sha256"], run_root)
            with self.assertRaisesRegex(ValueError, "before freeze"):
                unseal_for_evaluator_legacy("pilot-01", "0" * 64, run_root, Path(td) / "intake", "evaluator-A")

    def test_submission_mutation_after_freeze_blocks_unseal(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, _ = self.setup_run(root)
            frozen = freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)
            (intake / "candidate-01" / "submission.json").write_bytes(self.submission("tampered"))
            with self.assertRaisesRegex(ValueError, "changed after freeze"):
                unseal_for_evaluator_legacy("pilot-01", frozen["manifest"]["manifest_sha256"], run_root, intake, "evaluator-A")

    def test_receipt_mutation_after_freeze_blocks_unseal(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, _ = self.setup_run(root)
            frozen = freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)
            receipt = intake / "candidate-01" / "receipt.json"
            receipt.write_text(receipt.read_text() + " ", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "receipt changed"):
                unseal_for_evaluator_legacy("pilot-01", frozen["manifest"]["manifest_sha256"], run_root, intake, "evaluator-A")

    def test_wrong_run_package_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            run_root = Path(td) / "runs"
            run = initialize_run("pilot-01", self.package["package_sha256"], run_root)
            with self.assertRaisesRegex(ValueError, "package digest mismatch"):
                assert_intake_open(run, "0" * 64)

    def test_duplicate_submission_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, run = self.setup_run(root)
            with self.assertRaises(FileExistsError):
                accept(self.package, self.submission(), intake, run)
            self.assertEqual(len(list(intake.glob("*/submission.json"))), 1)

    def test_tampered_event_chain_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            run_root = Path(td) / "runs"
            run = initialize_run("pilot-01", self.package["package_sha256"], run_root)
            path = run / "events.jsonl"
            path.write_bytes(path.read_bytes().replace(b"RUN_OPENED", b"RUN_CLOSED"))
            with self.assertRaisesRegex(ValueError, "event digest mismatch"):
                _load_events(run)



    def test_incomplete_intake_directory_blocks_freeze(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, _ = self.setup_run(root)
            partial = intake / "partial-write"
            partial.mkdir()
            (partial / "submission.json").write_bytes(self.submission("partial-write"))
            with self.assertRaisesRegex(ValueError, "incomplete intake directory"):
                freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)
            self.assertFalse((run_root / "pilot-01" / "frozen-manifest.json").exists())

    def test_intake_directory_must_match_receipt_id(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, _ = self.setup_run(root)
            (intake / "candidate-01").rename(intake / "renamed-folder")
            with self.assertRaisesRegex(ValueError, "directory name"):
                freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)

    def test_frozen_manifest_raw_file_mutation_blocks_unseal(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, _ = self.setup_run(root)
            frozen = freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)
            manifest_path = run_root / "pilot-01" / "frozen-manifest.json"
            manifest_path.write_bytes(manifest_path.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "file bytes changed"):
                unseal_for_evaluator_legacy("pilot-01", frozen["manifest"]["manifest_sha256"], run_root, intake, "evaluator-A")

    def test_unknown_lifecycle_transition_is_rejected(self):
        from segmentation11_p1_run_lifecycle import canonical_bytes, sha256, _state
        with tempfile.TemporaryDirectory() as td:
            run_root = Path(td) / "runs"
            run = initialize_run("pilot-01", self.package["package_sha256"], run_root)
            event_path = run / "events.jsonl"
            event = json.loads(event_path.read_text(encoding="utf-8"))
            event["event_type"] = "UNRECOGNIZED_EVENT"
            core = {k: v for k, v in event.items() if k != "event_sha256"}
            event["event_sha256"] = sha256(canonical_bytes(core))
            event_path.write_bytes(canonical_bytes(event) + b"\n")
            with self.assertRaisesRegex(ValueError, "transition sequence"):
                _state(run)


    def test_orphaned_manifest_blocks_unsafe_freeze_retry(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root = root / "runs"
            intake = root / "intake"
            run = initialize_run("pilot-01", self.package["package_sha256"], run_root)
            accept(self.package, self.submission(), intake, run)
            orphan = run / "frozen-manifest.json"
            orphan.write_text('{"partial":true}\\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "orphaned frozen manifest"):
                freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)
            self.assertEqual(orphan.read_text(encoding="utf-8"), '{"partial":true}\\n')
            self.assertEqual([e["event_type"] for e in _load_events(run)], ["RUN_OPENED"])

    def test_unseal_rejects_symlinked_submission_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, _ = self.setup_run(root)
            frozen = freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)
            submission_path = intake / "candidate-01" / "submission.json"
            outside = root / "outside.json"
            outside.write_bytes(submission_path.read_bytes())
            submission_path.unlink()
            submission_path.symlink_to(outside)
            with self.assertRaisesRegex(ValueError, "not a regular file"):
                unseal_for_evaluator_legacy("pilot-01", frozen["manifest"]["manifest_sha256"], run_root, intake, "evaluator-A")

    def test_unseal_rejects_unsafe_manifest_submission_id(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, _ = self.setup_run(root)
            frozen = freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)
            manifest_path = run_root / "pilot-01" / "frozen-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["submissions"][0]["submission_id"] = "../outside"
            core = {k: v for k, v in manifest.items() if k != "manifest_sha256"}
            from segmentation11_p1_run_lifecycle import canonical_bytes, sha256
            manifest["manifest_sha256"] = sha256(canonical_bytes(core))
            manifest_raw = json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8") + b"\n"
            manifest_path.write_bytes(manifest_raw)
            events_path = run_root / "pilot-01" / "events.jsonl"
            events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()]
            events[1]["payload"]["manifest_sha256"] = manifest["manifest_sha256"]
            events[1]["payload"]["manifest_file_sha256"] = sha256(manifest_raw)
            event_core = {k: v for k, v in events[1].items() if k != "event_sha256"}
            events[1]["event_sha256"] = sha256(canonical_bytes(event_core))
            events_path.write_bytes(canonical_bytes(events[0]) + b"\n" + canonical_bytes(events[1]) + b"\n")
            with self.assertRaisesRegex(ValueError, "unsafe submission ID"):
                unseal_for_evaluator_legacy("pilot-01", manifest["manifest_sha256"], run_root, intake, "evaluator-A")


    def test_freeze_fails_closed_when_lifecycle_lock_is_held(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, run = self.setup_run(root)
            with lifecycle_lock(run):
                with self.assertRaisesRegex(ValueError, "lock is held or stale"):
                    freeze_run("pilot-01", self.package["package_sha256"], intake, run_root)
            self.assertFalse((run / ".lifecycle.lock").exists())
            self.assertFalse((run / "frozen-manifest.json").exists())

    def test_lifecycle_lock_is_released_after_exception(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, run = self.setup_run(root)
            with self.assertRaisesRegex(ValueError, "run package digest mismatch"):
                with lifecycle_lock(run):
                    assert_intake_open(run, "0" * 64)
            self.assertFalse((run / ".lifecycle.lock").exists())


    def test_lifecycle_persists_files_and_directory_entries_with_fsync(self):
        import os
        import stat
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root = root / "runs"
            intake = root / "intake"
            intake.mkdir()
            real_fsync = os.fsync
            synced_kinds = []

            def tracked_fsync(fd):
                synced_kinds.append("directory" if stat.S_ISDIR(os.fstat(fd).st_mode) else "file")
                return real_fsync(fd)

            with patch("segmentation11_p1_run_lifecycle.os.fsync", side_effect=tracked_fsync):
                run = initialize_run("durable-run", self.package["package_sha256"], run_root)
                submission = self.submission("durable-candidate")
                accept(self.package, submission, intake, run)
                freeze_run("durable-run", self.package["package_sha256"], intake, run_root)

            self.assertIn("file", synced_kinds)
            self.assertIn("directory", synced_kinds)
            self.assertGreaterEqual(synced_kinds.count("file"), 4)
            self.assertGreaterEqual(synced_kinds.count("directory"), 4)


    def test_manifest_fsync_failure_preserves_lock_and_orphan_evidence(self):
        from unittest.mock import patch
        import segmentation11_p1_run_lifecycle as lifecycle
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root = root / "runs"
            intake = root / "intake"
            run = initialize_run("manifest-fsync-fail", self.package["package_sha256"], run_root)
            accept(self.package, self.submission("manifest-fsync-candidate"), intake, run)
            real_fsync_file = lifecycle._fsync_file

            def fail_manifest(fd, artifact):
                if artifact == "frozen manifest":
                    raise lifecycle.DurabilityError("injected manifest fsync failure")
                return real_fsync_file(fd, artifact)

            with patch.object(lifecycle, "_fsync_file", side_effect=fail_manifest):
                with self.assertRaisesRegex(lifecycle.DurabilityError, "manifest fsync failure"):
                    freeze_run("manifest-fsync-fail", self.package["package_sha256"], intake, run_root)

            self.assertTrue((run / ".lifecycle.lock").exists())
            self.assertTrue((run / "frozen-manifest.json").is_file())
            self.assertEqual([e["event_type"] for e in _load_events(run)], ["RUN_OPENED"])
            with self.assertRaisesRegex(ValueError, "lock is held or stale"):
                freeze_run("manifest-fsync-fail", self.package["package_sha256"], intake, run_root)

    def test_event_fsync_failure_preserves_lock_and_blocks_followup(self):
        from unittest.mock import patch
        import segmentation11_p1_run_lifecycle as lifecycle
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root = root / "runs"
            intake = root / "intake"
            run = initialize_run("event-fsync-fail", self.package["package_sha256"], run_root)
            accept(self.package, self.submission("event-fsync-candidate"), intake, run)
            real_fsync_file = lifecycle._fsync_file

            def fail_event(fd, artifact):
                if artifact == "event ledger":
                    raise lifecycle.DurabilityError("injected event fsync failure")
                return real_fsync_file(fd, artifact)

            with patch.object(lifecycle, "_fsync_file", side_effect=fail_event):
                with self.assertRaisesRegex(lifecycle.DurabilityError, "event fsync failure"):
                    freeze_run("event-fsync-fail", self.package["package_sha256"], intake, run_root)

            self.assertTrue((run / ".lifecycle.lock").exists())
            self.assertEqual([e["event_type"] for e in _load_events(run)],
                             ["RUN_OPENED", "RUN_FROZEN"])
            with self.assertRaisesRegex(ValueError, "lock is held or stale"):
                freeze_run("event-fsync-fail", self.package["package_sha256"], intake, run_root)

    def _completed_panel_ledger(self, path):
        items = [
            {"item_id": "seg-1", "context_family_id": "family-1",
             "raw_text": "边界样本甲", "context": "包含前后文的原始片段甲"},
            {"item_id": "seg-2", "context_family_id": "family-2",
             "raw_text": "边界样本乙", "context": "包含前后文的原始片段乙"},
        ]
        prepared = prepare_panel(items=items, reviewer_ids=["reviewer-a", "reviewer-b"],
                                 third_reviewer_id="reviewer-c",
                                 protocol_version="SEG11-PANEL-BIND-01",
                                 randomization_seed=20261221)
        ledger = DurableReferencePanelLedger(path)
        ledger.record_panel_prepared(prepared)
        submissions = []
        for reviewer in ("reviewer-a", "reviewer-b"):
            packet = prepared["reviewer_packets"][reviewer]
            responses = {
                "seg-1": {"decision": "UNIT", "rationale": "上下文支持该边界"},
                "seg-2": {"decision": "UNKNOWN", "rationale": "证据不足，暂不判定"},
            }
            submission = make_submission(packet=packet, responses=responses)
            ledger.record_submission(submission)
            submissions.append(submission)
        result = evaluate_panel(prepared=prepared, sealed_submissions=submissions)
        ledger.record_evaluation(result)
        return prepared

    def test_freeze_binds_completed_reference_panel_ledger_and_unseal_verifies_it(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, run = self.setup_run(root)
            panel_path = root / "panel-ledger.json"
            prepared = self._completed_panel_ledger(panel_path)
            frozen = freeze_run(
                "pilot-01", self.package["package_sha256"], intake, run_root,
                reference_panel_ledger_path=panel_path,
                reference_panel_manifest_sha256=prepared["evaluator_manifest"]["manifest_sha256"],
            )
            entry = frozen["manifest"]["reference_panel"]
            self.assertEqual(entry["manifest_sha256"],
                             prepared["evaluator_manifest"]["manifest_sha256"])
            self.assertTrue((run / "reference-panel-ledger.json").is_file())
            unsealed = unseal_for_evaluator_legacy(
                "pilot-01", frozen["manifest"]["manifest_sha256"],
                run_root, intake, "evaluator-A")
            self.assertEqual(unsealed["event_type"], "EVALUATOR_UNSEALED")

    def test_reference_panel_evidence_mutation_blocks_unseal(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, run = self.setup_run(root)
            panel_path = root / "panel-ledger.json"
            prepared = self._completed_panel_ledger(panel_path)
            frozen = freeze_run(
                "pilot-01", self.package["package_sha256"], intake, run_root,
                reference_panel_ledger_path=panel_path,
                reference_panel_manifest_sha256=prepared["evaluator_manifest"]["manifest_sha256"],
            )
            evidence = run / "reference-panel-ledger.json"
            evidence.write_bytes(evidence.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "changed after freeze"):
                unseal_for_evaluator_legacy(
                    "pilot-01", frozen["manifest"]["manifest_sha256"],
                    run_root, intake, "evaluator-A")

    def test_reference_panel_must_be_completed_before_freeze(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, _ = self.setup_run(root)
            panel_path = root / "panel-ledger.json"
            panel = DurableReferencePanelLedger(panel_path)
            prepared = prepare_panel(
                items=[{"item_id": "i1", "context_family_id": "f1",
                        "raw_text": "待评估文本", "context": "完整上下文"}],
                reviewer_ids=["reviewer-a", "reviewer-b"],
                third_reviewer_id="reviewer-c", protocol_version="SEG11-INCOMPLETE",
                randomization_seed=1)
            panel.record_panel_prepared(prepared)
            with self.assertRaisesRegex(ValueError, "one prepared and one evaluated"):
                freeze_run(
                    "pilot-01", self.package["package_sha256"], intake, run_root,
                    reference_panel_ledger_path=panel_path,
                    reference_panel_manifest_sha256=prepared["evaluator_manifest"]["manifest_sha256"])


    def test_freeze_binds_candidate_ab_identity_map_digest(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            run_root, intake, run = self.setup_run(root)
            ledger_path = root / "candidate-panel-ledger.json"
            prepared = prepare_candidate_comparison(
                pairs=[
                    {"pair_id": "pair-01", "context": "原始上下文一",
                     "candidate_a": "候选甲一", "candidate_b": "候选乙一"},
                    {"pair_id": "pair-02", "context": "原始上下文二",
                     "candidate_a": "候选甲二", "candidate_b": "候选乙二"},
                ],
                reviewer_ids=["reviewer-a", "reviewer-b"],
                third_reviewer_id="reviewer-c",
                protocol_version="SEG11-FROZEN-AB-01",
                randomization_seed=20261221,
            )
            ledger = DurableReferencePanelLedger(ledger_path)
            record_candidate_comparison_prepared(ledger=ledger, prepared=prepared)
            submissions = []
            for reviewer in ("reviewer-a", "reviewer-b"):
                packet = prepared["reviewer_packets"][reviewer]
                responses = {
                    item["item_id"]: {"decision": "UNIT", "rationale": "依据上下文判断"}
                    for item in packet["items"]
                }
                submission = make_submission(packet=packet, responses=responses)
                ledger.record_submission(submission)
                submissions.append(submission)
            comparison = evaluate_candidate_comparison(
                prepared=prepared, sealed_submissions=submissions)
            ledger.record_evaluation(comparison["panel_evaluation"])
            frozen = freeze_run(
                "pilot-01", self.package["package_sha256"], intake, run_root,
                reference_panel_ledger_path=ledger_path,
                reference_panel_manifest_sha256=prepared["evaluator_manifest"]["manifest_sha256"],
            )
            entry = frozen["manifest"]["reference_panel"]
            self.assertEqual(
                entry["candidate_manifest_sha256"],
                prepared["candidate_manifest"]["manifest_sha256"],
            )
            self.assertEqual(
                entry["manifest_sha256"],
                prepared["candidate_manifest"]["panel_manifest_sha256"],
            )


if __name__ == "__main__":
    unittest.main()
