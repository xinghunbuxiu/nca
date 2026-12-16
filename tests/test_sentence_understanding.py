import unittest

from nca.language_understanding import ChineseLexicon, LexicalEntry, SentenceUnderstandingModel


class SentenceUnderstandingModelTests(unittest.TestCase):
    def setUp(self):
        self.model = SentenceUnderstandingModel()

    def test_i_love_you_composes_speaker_relation_and_listener(self):
        result = self.model.understand("我爱你")
        self.assertEqual(result.status, "UNDERSTOOD")
        frame = result.frames[0]
        self.assertEqual(frame.kind, "AFFECTIVE_RELATION")
        self.assertEqual(dict(frame.roles), {"experiencer": "我", "relation": "爱", "target": "你"})

    def test_negation_changes_polarity_not_relation_identity(self):
        positive = self.model.understand("我爱你").frames[0]
        negative = self.model.understand("我不爱你").frames[0]
        self.assertTrue(positive.polarity)
        self.assertFalse(negative.polarity)
        self.assertEqual(positive.predicate, negative.predicate)

    def test_love_to_eat_is_preference_for_action_not_personal_affection(self):
        frame = self.model.understand("我爱吃苹果").frames[0]
        self.assertEqual(frame.kind, "PREFERENCE_FOR_ACTION")
        self.assertEqual(dict(frame.roles)["preferred_action"], "吃苹果")

    def test_emotion_without_experiencer_does_not_invent_one(self):
        frame = self.model.understand("今天好高兴").frames[0]
        self.assertEqual(frame.kind, "STATE")
        self.assertIsNone(dict(frame.roles)["experiencer"])
        self.assertEqual(frame.temporal, "今天")
        self.assertIn("DEGREE:好", frame.modifiers)

    def test_emotion_with_explicit_experiencer(self):
        frame = self.model.understand("我今天很高兴").frames[0]
        self.assertEqual(dict(frame.roles)["experiencer"], "我")
        self.assertEqual(frame.temporal, "今天")

    def test_reason_clause_is_composed_but_not_claimed_as_verified_causation(self):
        result = self.model.understand("今天好高兴，因为快要过年了。")
        self.assertEqual(result.status, "UNDERSTOOD")
        self.assertEqual(len(result.frames), 2)
        self.assertEqual(result.discourse_relations[0].relation, "CAUSE_EXPLANATION")
        self.assertEqual(result.discourse_relations[0].source_clause, "快要过年了")
        self.assertEqual(result.discourse_relations[0].target_clause, "今天好高兴")

    def test_near_future_is_not_misread_as_past(self):
        frame = self.model.understand("快要过年了").frames[0]
        self.assertEqual(frame.kind, "EVENT_EXPECTATION")
        self.assertIn("IMMINENT_FUTURE", frame.modifiers)

    def test_third_person_action_keeps_roles(self):
        frame = self.model.understand("她帮助过他").frames[0]
        self.assertEqual(dict(frame.roles), {"agent": "她", "patient": "他"})
        self.assertEqual(frame.aspect, "EXPERIENTIAL_ASPECT")

    def test_comma_does_not_create_causation(self):
        result = self.model.understand("今天好高兴，快要过年了")
        self.assertEqual(result.status, "UNDERSTOOD")
        self.assertEqual(result.discourse_relations, ())

    def test_unknown_clause_is_not_fabricated(self):
        result = self.model.understand("我爱你，火星正在唱歌")
        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(result.unknown_segments, ("火星正在唱歌",))

    def test_unsupported_input_returns_unknown(self):
        result = self.model.understand("量子纠缠改变了我的命运")
        self.assertEqual(result.status, "UNKNOWN")
        self.assertEqual(result.frames, ())

    def test_lexicon_can_be_extended(self):
        lexicon = ChineseLexicon([LexicalEntry("兴奋", "ADJECTIVE", "POSITIVE_EMOTION")])
        result = SentenceUnderstandingModel(lexicon).understand("今天兴奋")
        self.assertEqual(result.status, "UNDERSTOOD")
        self.assertEqual(result.frames[0].predicate, "兴奋")

    def test_lexicon_rejects_conflicting_redefinition(self):
        lexicon = ChineseLexicon()
        with self.assertRaises(ValueError):
            lexicon.add(LexicalEntry("我", "NOUN", "OBJECT"))

    def test_contrast_and_omitted_subject_are_composed(self):
        result = self.model.understand("他不喜欢苹果，但喜欢梨")
        self.assertEqual(result.status, "UNDERSTOOD")
        self.assertEqual(len(result.frames), 2)
        self.assertEqual(result.discourse_relations[0].relation, "CONTRAST")
        self.assertEqual(dict(result.frames[1].roles)["experiencer"], "他")

    def test_tokenizer_preserves_unknown_runs(self):
        tokens = self.model.lexicon.scan("我爱火星")
        self.assertEqual([item.surface for item in tokens], ["我", "爱", "火星"])
        self.assertEqual(tokens[-1].category, "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
