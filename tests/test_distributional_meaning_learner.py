import unittest

from nca.distributional_meaning_learner import DistributionalMeaningLearner


class DistributionalMeaningLearnerTests(unittest.TestCase):
    def corpus(self):
        return {
            "a1": "主人养猫",
            "a2": "主人养狗",
            "a3": "我照顾猫",
            "a4": "我照顾狗",
            "a5": "猫需要食物",
            "a6": "狗需要食物",
            "a7": "猫在家里",
            "a8": "狗在家里",
            "a9": "猫喜欢玩耍",
            "a10": "狗喜欢玩耍",
            "b1": "司机驾驶汽车",
            "b2": "汽车行驶很快",
            "b3": "汽车停在车库",
            "b4": "我购买汽车",
            "b5": "汽车需要维修",
            "b6": "汽车耗油",
        }

    def test_learns_context_vectors_without_semantic_labels(self):
        learner = DistributionalMeaningLearner(min_occurrences=3)
        report = learner.fit(self.corpus(), ("猫", "狗", "汽车"))
        self.assertEqual(report["eligible_count"], 3)
        self.assertEqual(report["window_radius"], 3)\n        self.assertIn("offset-aware-character-window-PPMI", report["representation"])
        animal_similarity = learner.similarity("猫", "狗")["similarity"]
        vehicle_similarity = learner.similarity("猫", "汽车")["similarity"]
        self.assertGreater(animal_similarity, vehicle_similarity)

    def test_wider_window_adds_offset_specific_context_features(self):\n        narrow = DistributionalMeaningLearner(min_occurrences=2, window_radius=1)\n        wide = DistributionalMeaningLearner(min_occurrences=2, window_radius=3)\n        narrow_report = narrow.fit(self.corpus(), ("猫", "狗", "汽车"))\n        wide_report = wide.fit(self.corpus(), ("猫", "狗", "汽车"))\n        self.assertGreater(wide_report["context_feature_count"], narrow_report["context_feature_count"])\n\n    def test_unknown_candidate_is_not_forced_into_known_space(self):
        learner = DistributionalMeaningLearner()
        learner.fit(self.corpus(), ("猫", "狗", "汽车"))
        self.assertEqual(learner.similarity("猫", "飞机")["status"], "UNKNOWN")
        self.assertIsNone(learner.similarity("猫", "飞机")["similarity"])
        self.assertEqual(learner.neighbors("飞机")["status"], "UNKNOWN")

    def test_neighbors_are_ranked_and_exclude_self(self):
        learner = DistributionalMeaningLearner()
        learner.fit(self.corpus(), ("猫", "狗", "汽车"))
        result = learner.neighbors("猫", limit=2)
        self.assertEqual(result["status"], "KNOWN")
        self.assertEqual(result["neighbors"][0]["surface"], "狗")
        self.assertNotIn("猫", [row["surface"] for row in result["neighbors"]])

    def test_input_order_does_not_change_similarity(self):
        corpus = self.corpus()
        first = DistributionalMeaningLearner()
        first.fit(corpus, ("猫", "狗", "汽车"))
        second = DistributionalMeaningLearner()
        second.fit(dict(reversed(list(corpus.items()))), ("汽车", "狗", "猫"))
        self.assertAlmostEqual(
            first.similarity("猫", "狗")["similarity"],
            second.similarity("猫", "狗")["similarity"],
        )

    def test_rejects_duplicate_candidate_and_invalid_options(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            DistributionalMeaningLearner().fit(self.corpus(), ("猫", "猫"))
        with self.assertRaises(ValueError):
            DistributionalMeaningLearner(min_occurrences=0)

    def test_requires_fit(self):
        with self.assertRaisesRegex(ValueError, "fit"):
            DistributionalMeaningLearner().similarity("猫", "狗")


if __name__ == "__main__":
    unittest.main()
