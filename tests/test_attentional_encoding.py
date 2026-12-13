import unittest

from nca.attention import AttentionResult, AttendedSignal
from nca.attentional_encoding import encode_attended_signals
from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility


class AttentionalEncodingTests(unittest.TestCase):
    def setUp(self):
        self.ledger = EpisodeLedger()
        self.memory = MemoryAccessibility(self.ledger)

    def _episode(self, event_id, observed_features):
        self.ledger.append(
            event_id=event_id,
            event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"attended_features": list(observed_features)},
        )

    def test_only_attended_signals_become_memory_cues(self):
        self._episode("episode-1", ("visual-edge", "auditory-impact"))
        attention = AttentionResult(
            capacity=1.0,
            used_capacity=1.0,
            attended=(AttendedSignal("visual-edge", "visual", 0.8, 1.0),),
            unattended_signal_ids=("auditory-impact",),
        )
        trace = encode_attended_signals(
            self.memory, "episode-1", attention, tick=0, encoding_strength=0.6
        )
        self.assertEqual(trace.cue_signature, ("visual-edge",))
        self.assertNotIn("auditory-impact", trace.cue_signature)

    def test_no_attention_means_no_memory_trace(self):
        self._episode("episode-2", ())
        attention = AttentionResult(1.0, 0.0, (), ("signal-a", "signal-b"))
        result = encode_attended_signals(
            self.memory, "episode-2", attention, tick=0, encoding_strength=1.0
        )
        self.assertIsNone(result)
        self.assertEqual(self.memory.traces, ())

    def test_attention_priority_does_not_automatically_set_encoding_strength(self):
        self._episode("episode-3", ("signal-a",))
        attention = AttentionResult(
            1.0, 1.0, (AttendedSignal("signal-a", "visual", 1.0, 1.0),), ()
        )
        trace = encode_attended_signals(
            self.memory, "episode-3", attention, tick=0, encoding_strength=0.25
        )
        self.assertEqual(trace.encoding_strength, 0.25)

    def test_rejects_wrong_types_and_duplicate_attended_ids(self):
        with self.assertRaises(TypeError):
            encode_attended_signals(self.memory, "x", object(), tick=0, encoding_strength=0.5)
        self._episode("episode-4", ("signal-a",))
        attention = AttentionResult(
            2.0, 2.0,
            (
                AttendedSignal("signal-a", "visual", 0.8, 1.0),
                AttendedSignal("signal-a", "audio", 0.7, 1.0),
            ),
            (),
        )
        with self.assertRaises(ValueError):
            encode_attended_signals(
                self.memory, "episode-4", attention, tick=0, encoding_strength=0.5
            )


if __name__ == "__main__":
    unittest.main()
