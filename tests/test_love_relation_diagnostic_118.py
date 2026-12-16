"""Prototype 118: diagnose object-sensitive interpretation of 爱."""
import unittest

from nca.language_understanding import SentenceUnderstandingModel


class LoveRelationDiagnostic118Tests(unittest.TestCase):
    def setUp(self):
        self.model = SentenceUnderstandingModel()

    def test_object_lexical_types_differ_but_current_relation_kind_collapses(self):
        interpersonal = self.model.understand("我爱你")
        domain_interest = self.model.understand("我爱科学")
        interpersonal_target = next(t for t in interpersonal.tokens if t.surface == "你")
        domain_target = next(t for t in domain_interest.tokens if t.surface == "科学")
        self.assertEqual(interpersonal_target.semantic_type, "SECOND_PERSON_SINGULAR")
        self.assertEqual(domain_target.semantic_type, "KNOWLEDGE_DOMAIN")
        self.assertEqual(interpersonal.frames[0].kind, "AFFECTIVE_RELATION")
        self.assertEqual(domain_interest.frames[0].kind, "AFFECTIVE_RELATION")

    def test_predicate_spelling_controls_current_relation_kind(self):
        love = self.model.understand("我爱科学").frames[0]
        like = self.model.understand("我喜欢科学").frames[0]
        self.assertEqual(love.kind, "AFFECTIVE_RELATION")
        self.assertEqual(like.kind, "PREFERENCE_RELATION")
        self.assertEqual(dict(love.roles)["target"], dict(like.roles)["target"])

    def test_action_object_is_separated_by_surface_prefix_rule(self):
        frame = self.model.understand("我爱吃苹果").frames[0]
        self.assertEqual(frame.kind, "PREFERENCE_FOR_ACTION")
        self.assertEqual(dict(frame.roles)["preferred_action"], "吃苹果")


if __name__ == "__main__":
    unittest.main()
