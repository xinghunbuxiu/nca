import json
import tempfile
import unittest
from pathlib import Path

from nca.lexical_learning import LexiconError, LexiconLearner


DATA = Path(__file__).parents[1] / "data" / "lexicon" / "starter_zh_en.json"


class LexiconLearnerTests(unittest.TestCase):
    def setUp(self):
        self.learner = LexiconLearner()
        self.report = self.learner.learn(DATA)

    def test_learns_bilingual_inventory_counts(self):
        self.assertGreaterEqual(self.report["entries"], 40)
        self.assertGreater(self.report["chinese_entries"], 0)
        self.assertGreater(self.report["english_entries"], 0)

    def test_chinese_word_maps_to_english(self):
        result = self.learner.lookup("火车", "zh")
        self.assertEqual(result["status"], "KNOWN")
        self.assertEqual(result["translation"], "train")
        self.assertEqual(result["components"], ["火", "车"])

    def test_english_word_maps_to_chinese(self):
        result = self.learner.lookup("train", "en")
        self.assertEqual(result["status"], "KNOWN")
        self.assertEqual(result["translation"], "火车")

    def test_single_character_finds_compounds(self):
        result = self.learner.words_using_character("火")
        self.assertEqual(result["status"], "KNOWN")
        self.assertIn("火车", result["words"])
        self.assertIn("火山", result["words"])

    def test_english_spelling_is_returned_as_letters(self):
        result = self.learner.spell_english("train")
        self.assertEqual(result["letters"], ["t", "r", "a", "i", "n"])
        self.assertEqual(result["spelling"], "t-r-a-i-n")

    def test_unknown_terms_are_not_guessed(self):
        self.assertEqual(self.learner.lookup("量子意识", "zh")["status"], "UNKNOWN")
        self.assertEqual(self.learner.lookup("quasarship", "en")["status"], "UNKNOWN")

    def test_failed_learning_is_atomic(self):
        before = self.learner.lookup("火车", "zh")
        bad = {"schema_version": 1, "entries": [
            {"language": "zh", "term": "火车", "translation": "train", "gloss_zh": "", "gloss_en": "", "components": []},
            {"language": "zh", "term": "火车", "translation": "rail", "gloss_zh": "", "gloss_en": "", "components": []}
        ]}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.json"
            path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(LexiconError):
                self.learner.learn(path)
        self.assertEqual(self.learner.lookup("火车", "zh"), before)

    def test_lookup_requires_learning(self):
        fresh = LexiconLearner()
        with self.assertRaises(LexiconError):
            fresh.lookup("火车", "zh")


if __name__ == "__main__":
    unittest.main()
