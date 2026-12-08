import unittest

from nca.cognition import CognitiveRecord, Observation, Representation


class CognitiveFoundationTests(unittest.TestCase):
    def observation(self, observation_id="obs-1", content="A small cat sleeps.", source_id="user-doc"):
        return Observation.create(observation_id, content, source_id)

    def test_raw_observation_is_preserved_verbatim(self):
        raw = "  A small cat sleeps.\n"
        record = CognitiveRecord([self.observation(content=raw)])
        self.assertEqual(record.observations[0].content, raw)

    def test_content_hash_detects_tampering(self):
        item = self.observation()
        tampered = Observation(item.observation_id, "changed", item.source_id, item.modality, item.content_sha256)
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            CognitiveRecord([tampered])

    def test_same_id_same_observation_is_idempotent(self):
        item = self.observation()
        record = CognitiveRecord([item])
        self.assertFalse(record.add_observation(item))
        self.assertEqual(len(record.observations), 1)

    def test_same_id_different_observation_is_rejected(self):
        record = CognitiveRecord([self.observation()])
        with self.assertRaisesRegex(ValueError, "already exists"):
            record.add_observation(self.observation(content="different"))

    def test_identical_content_from_two_sources_remains_two_observations(self):
        first = self.observation("obs-a", "same text", "source-a")
        second = self.observation("obs-b", "same text", "source-b")
        record = CognitiveRecord([first, second])
        self.assertEqual(len(record.observations), 2)
        self.assertEqual(record.observations[0].content_sha256, record.observations[1].content_sha256)

    def test_representation_must_reference_existing_observation(self):
        record = CognitiveRecord()
        candidate = Representation("rep-1", "missing", "phrase", "cat", 8, 11)
        with self.assertRaisesRegex(ValueError, "existing observation"):
            record.add_representation(candidate)

    def test_representation_span_must_match_source_exactly(self):
        record = CognitiveRecord([self.observation()])
        candidate = Representation("rep-1", "obs-1", "entity", "dog", 8, 11)
        with self.assertRaisesRegex(ValueError, "does not match"):
            record.add_representation(candidate)

    def test_valid_representation_is_candidate_not_fact(self):
        record = CognitiveRecord([self.observation()])
        candidate = Representation("rep-1", "obs-1", "noun_phrase", "small cat", 2, 11)
        self.assertTrue(record.add_representation(candidate))
        self.assertEqual(record.representations[0].status, "CANDIDATE")

    def test_verified_status_cannot_be_inserted_as_representation(self):
        record = CognitiveRecord([self.observation()])
        candidate = Representation("rep-1", "obs-1", "entity", "cat", 8, 11, "VERIFIED")
        with self.assertRaisesRegex(ValueError, "remain CANDIDATE"):
            record.add_representation(candidate)

    def test_invalid_spans_are_rejected(self):
        record = CognitiveRecord([self.observation()])
        for start, end in [(-1, 3), (3, 3), (0, 999)]:
            with self.subTest(start=start, end=end):
                candidate = Representation("rep", "obs-1", "span", "A", start, end)
                with self.assertRaises(ValueError):
                    record.add_representation(candidate)

    def test_duplicate_representation_is_idempotent_but_conflict_rejected(self):
        record = CognitiveRecord([self.observation()])
        candidate = Representation("rep-1", "obs-1", "entity", "cat", 8, 11)
        self.assertTrue(record.add_representation(candidate))
        self.assertFalse(record.add_representation(candidate))
        changed = Representation("rep-1", "obs-1", "entity", "Cat", 8, 11)
        with self.assertRaisesRegex(ValueError, "already exists"):
            record.add_representation(changed)

    def test_snapshot_restore_round_trip(self):
        record = CognitiveRecord([self.observation()])
        record.add_representation(Representation("rep-1", "obs-1", "noun_phrase", "small cat", 2, 11))
        self.assertEqual(CognitiveRecord.restore(record.snapshot()).snapshot(), record.snapshot())

    def test_snapshot_rejects_float_schema_version(self):
        with self.assertRaisesRegex(ValueError, "schema"):
            CognitiveRecord.restore({"schema_version": 1.0, "observations": [], "representations": []})

    def test_snapshot_rejects_unknown_fields(self):
        payload = CognitiveRecord([self.observation()]).snapshot()
        payload["observations"][0]["truth"] = True
        with self.assertRaisesRegex(ValueError, "invalid observation"):
            CognitiveRecord.restore(payload)


if __name__ == "__main__":
    unittest.main()
