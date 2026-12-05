import unittest

from nca.cognition import Observation
from nca.candidate_discovery import CandidateDiscoveryConfig, discover_candidates


class NCA3RawCandidateDiscoveryTests(unittest.TestCase):
    def obs(self, oid, text, source=None):
        return Observation.create(oid, text, source or oid)

    def test_repeated_pattern_is_discovered_from_raw_observations(self):
        rows = [self.obs("a", "red-fox"), self.obs("b", "blue-fox")]
        candidates = discover_candidates(rows, CandidateDiscoveryConfig(3, 3, 2, 1))
        fox = next(item for item in candidates if item.value == "fox")
        self.assertEqual(fox.occurrence_count, 2)
        self.assertEqual({item.observation_id for item in fox.occurrences}, {"a", "b"})
        self.assertEqual(fox.status, "CANDIDATE")

    def test_overlapping_occurrences_are_retained(self):
        candidates = discover_candidates(
            [self.obs("a", "aaaa")], CandidateDiscoveryConfig(2, 2, 2, 0, 1)
        )
        aa = next(item for item in candidates if item.value == "aa")
        self.assertEqual([(x.start, x.end) for x in aa.occurrences], [(0, 2), (1, 3), (2, 4)])

    def test_overlapping_candidate_values_are_not_forced_into_one_segmentation(self):
        candidates = discover_candidates(
            [self.obs("a", "abcabc")], CandidateDiscoveryConfig(2, 3, 2, 0, 1)
        )
        values = {item.value for item in candidates}
        self.assertTrue({"ab", "abc", "bc"}.issubset(values))

    def test_provenance_is_preserved_for_distinct_sources(self):
        candidates = discover_candidates(
            [self.obs("a", "token", "source-1"), self.obs("b", "token", "source-2")],
            CandidateDiscoveryConfig(5, 5, 2, 0),
        )
        token = next(item for item in candidates if item.value == "token")
        self.assertEqual({x.source_id for x in token.occurrences}, {"source-1", "source-2"})

    def test_unicode_offsets_match_exact_original_substring(self):
        source = self.obs("a", "é猫é猫")
        candidates = discover_candidates([source], CandidateDiscoveryConfig(2, 2, 2, 1, 1))
        candidate = next(item for item in candidates if item.value == "é猫")
        for occurrence in candidate.occurrences:
            self.assertEqual(source.content[occurrence.start:occurrence.end], candidate.value)

    def test_context_statistics_are_surface_only(self):
        candidates = discover_candidates(
            [self.obs("a", "x-cat-y"), self.obs("b", "z-cat-w")],
            CandidateDiscoveryConfig(3, 3, 2, 2),
        )
        cat = next(item for item in candidates if item.value == "cat")
        self.assertEqual(cat.distinct_left_contexts, 2)
        self.assertEqual(cat.distinct_right_contexts, 2)
        self.assertEqual({x.left_context for x in cat.occurrences}, {"x-", "z-"})

    def test_repetition_inside_one_observation_does_not_meet_independent_support(self):
        result = discover_candidates(
            [self.obs("a", "cat-cat-cat")],
            CandidateDiscoveryConfig(3, 3, 2, 1, 2),
        )
        self.assertEqual(result, ())

    def test_distinct_observation_support_threshold_is_enforced(self):
        rows = [self.obs("a", "cat"), self.obs("b", "cat")]
        result = discover_candidates(
            rows, CandidateDiscoveryConfig(3, 3, 2, 0, 3)
        )
        self.assertEqual(result, ())

    def test_distinct_source_support_is_enforced(self):
        rows = [
            self.obs("a", "cat", "same-source"),
            self.obs("b", "cat", "same-source"),
            self.obs("c", "cat", "same-source"),
        ]
        result = discover_candidates(
            rows, CandidateDiscoveryConfig(3, 3, 2, 0, 2, 2)
        )
        self.assertEqual(result, ())

    def test_copied_content_does_not_count_as_distinct_independent_documents(self):
        rows = [
            self.obs(f"copy-{i}", "abcabc", f"claimed-source-{i}")
            for i in range(5)
        ]
        result = discover_candidates(
            rows, CandidateDiscoveryConfig(3, 3, 2, 0, 2, 5, 2)
        )
        self.assertEqual(result, ())

    def test_near_duplicate_documents_do_not_fake_distinct_content_families(self):
        rows = [
            self.obs("a", "prefix-common-tail-AAAA", "source-a"),
            self.obs("b", "prefix-common-tail-AAAB", "source-b"),
        ]
        permissive = discover_candidates(
            rows, CandidateDiscoveryConfig(6, 6, 2, 0, 2, 2, 2)
        )
        guarded = discover_candidates(
            rows, CandidateDiscoveryConfig(
                6, 6, 2, 0, 2, 2, 2,
                min_distinct_content_families=2,
                near_duplicate_jaccard_threshold=0.70,
                near_duplicate_shingle_size=3,
            )
        )
        self.assertTrue(any(item.value == "common" for item in permissive))
        self.assertFalse(any(item.value == "common" for item in guarded))

    def test_unrelated_documents_remain_separate_content_families(self):
        rows = [
            self.obs("a", "alpha-common-111", "source-a"),
            self.obs("b", "omega-common-999", "source-b"),
        ]
        guarded = discover_candidates(
            rows, CandidateDiscoveryConfig(
                6, 6, 2, 0, 2, 2, 2,
                min_distinct_content_families=2,
                near_duplicate_jaccard_threshold=0.80,
                near_duplicate_shingle_size=3,
            )
        )
        self.assertTrue(any(item.value == "common" for item in guarded))

    def test_single_occurrence_is_not_proposed(self):
        result = discover_candidates(
            [self.obs("a", "once"), self.obs("b", "else")],
            CandidateDiscoveryConfig(4, 4, 2, 0),
        )
        self.assertEqual(result, ())

    def test_invalid_configurations_are_rejected(self):
        configs = [
            CandidateDiscoveryConfig(0, 2, 2, 0),
            CandidateDiscoveryConfig(3, 2, 2, 0),
            CandidateDiscoveryConfig(1, 2, 1, 0),
            CandidateDiscoveryConfig(1, 2, 2, -1),
            CandidateDiscoveryConfig(1, 2, 2, 0, 0),
            CandidateDiscoveryConfig(1, 2, 2, 0, 1, 0),
            CandidateDiscoveryConfig(1, 2, 2, 0, 1, 1, 0),
            CandidateDiscoveryConfig(1.0, 2, 2, 0),
            CandidateDiscoveryConfig(1, 2, 2, 0, min_distinct_content_families=0),
            CandidateDiscoveryConfig(1, 2, 2, 0, near_duplicate_jaccard_threshold=0.0),
            CandidateDiscoveryConfig(1, 2, 2, 0, near_duplicate_shingle_size=0),
        ]
        for config in configs:
            with self.subTest(config=config), self.assertRaises(ValueError):
                discover_candidates([], config)

    def test_tampered_observation_is_rejected(self):
        valid = self.obs("a", "abc")
        bad = Observation(valid.observation_id, valid.content, valid.source_id, valid.modality, "bad")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            discover_candidates([bad])

    def test_duplicate_observation_ids_are_rejected(self):
        row = self.obs("a", "abc")
        with self.assertRaisesRegex(ValueError, "duplicate observation_id"):
            discover_candidates([row, row])

    def test_output_is_deterministic_and_order_independent(self):
        rows = [self.obs("b", "xxabc"), self.obs("a", "yyabc")]
        config = CandidateDiscoveryConfig(3, 3, 2, 1)
        self.assertEqual(discover_candidates(rows, config), discover_candidates(rows, config))
        self.assertEqual(
            [x.candidate_id for x in discover_candidates(rows, config)],
            [x.candidate_id for x in discover_candidates(reversed(rows), config)],
        )


if __name__ == "__main__":
    unittest.main()
