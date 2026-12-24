import unittest

from nca.dialogue_acts import extract_dialogue_act_cues


class DialogueActCueTests(unittest.TestCase):
    def test_question_cue_preserves_exact_span(self):
        result = extract_dialogue_act_cues("植物需要水吗？")
        self.assertEqual(result["status"], "SINGLE_LABEL_CUE")
        self.assertIn("QUESTION", result["labels"])
        spans = [cue["matched_text"] for cue in result["cues"]]
        self.assertIn("吗", spans)
        self.assertIn("？", spans)

    def test_overlapping_cues_are_not_forced_into_one_label(self):
        result = extract_dialogue_act_cues("不对，另外植物可能需要水吗？")
        self.assertEqual(result["status"], "OVERLAPPING_CUES")
        self.assertEqual(set(result["labels"]), {"CORRECTION", "SUPPLEMENT", "UNCERTAINTY", "QUESTION"})

    def test_negation_is_not_misreported_as_correction(self):
        result = extract_dialogue_act_cues("猫不是植物。")
        self.assertEqual(result["labels"], ["NEGATION"])
        self.assertEqual(result["status"], "SINGLE_LABEL_CUE")

    def test_acknowledgement_requires_whole_utterance_match(self):
        result = extract_dialogue_act_cues("好的，猫需要水。")
        self.assertNotIn("ACKNOWLEDGEMENT", result["labels"])

    def test_no_cue_is_explicitly_unclassified(self):
        result = extract_dialogue_act_cues("植物需要水。")
        self.assertEqual(result["status"], "NO_CUE")
        self.assertEqual(result["cues"], [])

    def test_non_string_input_is_rejected(self):
        with self.assertRaises(TypeError):
            extract_dialogue_act_cues(None)


if __name__ == "__main__":
    unittest.main()
