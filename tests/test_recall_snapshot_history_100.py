import unittest

from nca.episode_memory import EpisodeLedger
from experiments.recall_snapshot_history_100 import (
    _report_payload,
    persist_recall_snapshot,
    run_experiment,
    validate_recall_snapshot,
)


class RecallSnapshotHistory100Tests(unittest.TestCase):
    def test_later_episode_changes_future_candidate_without_rewriting_old_snapshot(self):
        result = run_experiment()
        self.assertEqual(result["first_report_candidates"], ["episode-early-blue-cup"])
        self.assertEqual(result["second_report_candidates"], ["episode-later-red-cup"])
        self.assertTrue(result["first_snapshot_unchanged"])

    def test_both_snapshots_retain_valid_evidence_lineage(self):
        result = run_experiment()
        self.assertTrue(result["first_snapshot_valid"])
        self.assertTrue(result["second_snapshot_valid"])

    def test_snapshot_event_preserves_recall_tick_cue_and_candidate_order(self):
        # The full experiment persists both snapshots and exposes their event data.
        from nca.episode_memory import EpisodeEventType
        from experiments.recall_snapshot_history_100 import _build_scenario
        ledger, report, cue = _build_scenario()
        snapshot = persist_recall_snapshot(ledger, report, cue, event_id="snapshot-check")
        event = ledger.get(snapshot.event_id)
        self.assertEqual(event.event_type, EpisodeEventType.MEMORY_RETRIEVAL)
        self.assertEqual(event.payload["recall_tick"], report.recall_tick)
        self.assertEqual(event.payload["cue_signature"], list(cue))
        self.assertEqual(tuple(event.payload["candidate_event_ids"]), report.candidate_event_ids)

    def test_snapshot_rejects_report_payload_mismatch(self):
        from dataclasses import replace
        from experiments.recall_snapshot_history_100 import _build_scenario
        ledger, report, cue = _build_scenario()
        snapshot = persist_recall_snapshot(ledger, report, cue, event_id="snapshot-check")
        altered = replace(report, recall_tick=report.recall_tick + 1)
        with self.assertRaisesRegex(ValueError, "recall_tick"):
            validate_recall_snapshot(ledger, altered, snapshot)

    def test_snapshot_metadata_cannot_be_detached_from_report(self):
        from dataclasses import replace
        from experiments.recall_snapshot_history_100 import _build_scenario
        ledger, report, cue = _build_scenario()
        snapshot = persist_recall_snapshot(ledger, report, cue, event_id="snapshot-check")
        forged = replace(snapshot, recalled_signal_ids=("detail:red",))
        with self.assertRaisesRegex(ValueError, "recalled signals"):
            validate_recall_snapshot(ledger, report, forged)

    def test_json_roundtrip_preserves_snapshot_and_origin_closure(self):
        from experiments.recall_snapshot_history_100 import _build_scenario
        ledger, report, cue = _build_scenario()
        snapshot = persist_recall_snapshot(ledger, report, cue, event_id="snapshot-check")
        restored = EpisodeLedger.from_json(ledger.to_json())
        self.assertTrue(validate_recall_snapshot(restored, report, snapshot))


if __name__ == "__main__":
    unittest.main()
