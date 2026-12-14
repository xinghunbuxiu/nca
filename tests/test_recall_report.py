import unittest

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility
from nca.recall_report import form_recall_report


class RecallReportTests(unittest.TestCase):
    def setUp(self):
        self.ledger = EpisodeLedger()
        for event_id in ("episode-a", "episode-b", "episode-c"):
            self.ledger.append(
                event_id=event_id,
                event_type=EpisodeEventType.PERCEPTION,
                source=EvidenceSource.SELF_PERCEPTION,
                payload={"frame": event_id},
            )
        self.memory = MemoryAccessibility(self.ledger, decay_rate=0.0)
        self.memory.encode("episode-a", cue_signature=("red", "round"), tick=1, encoding_strength=1.0)
        self.memory.encode("episode-b", cue_signature=("red", "warm"), tick=2, encoding_strength=0.4)
        self.memory.encode("episode-c", cue_signature=("blue", "cold"), tick=3, encoding_strength=1.0)

    def test_retrieval_candidates_are_ranked_then_capacity_limited(self):
        report = form_recall_report(
            self.memory, ("red",), tick=10, candidate_limit=1,
        )
        self.assertEqual(report.candidate_event_ids, ("episode-a",))
        self.assertEqual(report.recalled_signal_ids, ("red", "round"))
        self.assertEqual(report.evidence[0].source_event_ids, ("episode-a",))

    def test_multiple_candidates_compete_without_summing_support(self):
        report = form_recall_report(
            self.memory, ("red",), tick=10, candidate_limit=2, cue_strength=0.0,
        )
        self.assertEqual(report.candidate_event_ids, ("episode-a", "episode-b"))
        self.assertEqual(report.recalled_signal_ids, ("red", "round", "warm"))
        red = next(item for item in report.evidence if item.signal_id == "red")
        self.assertEqual(red.support_score, 0.5)
        self.assertEqual(red.source_event_ids, ("episode-a", "episode-b"))

    def test_shared_item_retains_all_selected_episode_sources(self):
        report = form_recall_report(
            self.memory, ("red",), tick=10, candidate_limit=2, cue_strength=0.0,
        )
        red = next(item for item in report.evidence if item.signal_id == "red")
        self.assertEqual(red.source_event_ids, ("episode-a", "episode-b"))
        self.assertEqual(red.support_score, 0.5)
        self.assertEqual(red.attribution_status, "AMBIGUOUS")
        self.assertEqual(
            tuple((item.event_id, item.context_signal_ids) for item in red.source_bindings),
            (("episode-a", ()), ("episode-b", ())),
        )

    def test_threshold_can_withhold_weakly_supported_items(self):
        report = form_recall_report(
            self.memory, ("red",), tick=10, candidate_limit=2,
            minimum_item_score=0.45, cue_strength=0.0,
        )
        self.assertEqual(report.recalled_signal_ids, ("red", "round"))

    def test_unrelated_cue_produces_no_report(self):
        report = form_recall_report(self.memory, ("unknown",), tick=10)
        self.assertEqual(report.candidate_event_ids, ())
        self.assertEqual(report.recalled_signal_ids, ())

    def test_report_does_not_mutate_memory_or_ledger(self):
        before = (self.memory.to_json(), self.ledger.to_json())
        form_recall_report(self.memory, ("red",), tick=10)
        self.assertEqual((self.memory.to_json(), self.ledger.to_json()), before)

    def test_invalid_limits_and_thresholds_are_rejected(self):
        with self.assertRaises(ValueError):
            form_recall_report(self.memory, ("red",), tick=10, candidate_limit=0)
        with self.assertRaises(ValueError):
            form_recall_report(self.memory, ("red",), tick=10, minimum_item_score=1.1)


if __name__ == "__main__":
    unittest.main()
