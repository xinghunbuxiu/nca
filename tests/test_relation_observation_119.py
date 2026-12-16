"""Prototype 119: preserve relational invariants without deciding word senses."""
import unittest

from nca.language_understanding import ChineseLexicon, LexicalEntry, SentenceUnderstandingModel
from experiments.relation_observation_119 import extract_relation_observation


class RelationObservation119Tests(unittest.TestCase):
    def setUp(self):
        self.model = SentenceUnderstandingModel()

    def observe(self, sentence):
        return extract_relation_observation(self.model.understand(sentence))

    def test_person_and_domain_objects_share_an_observable_role_skeleton(self):
        person = self.observe("我爱你")
        domain = self.observe("我爱科学")
        self.assertEqual(person.structural_roles, domain.structural_roles)
        self.assertEqual((person.source, person.predicate), (domain.source, domain.predicate))
        self.assertEqual(person.complement_evidence[0].semantic_type, "SECOND_PERSON_SINGULAR")
        self.assertEqual(domain.complement_evidence[0].semantic_type, "KNOWLEDGE_DOMAIN")

    def test_same_complement_can_be_observed_with_different_predicates(self):
        love = self.observe("我爱科学")
        like = self.observe("我喜欢科学")
        self.assertEqual(love.complement, like.complement)
        self.assertEqual(love.complement_evidence, like.complement_evidence)
        self.assertNotEqual(love.predicate, like.predicate)

    def test_negation_changes_polarity_without_changing_relation_slots(self):
        positive = self.observe("我爱你")
        negative = self.observe("我不爱你")
        self.assertEqual(positive.structural_roles, negative.structural_roles)
        self.assertEqual((positive.source, positive.predicate, positive.complement),
                         (negative.source, negative.predicate, negative.complement))
        self.assertTrue(positive.polarity)
        self.assertFalse(negative.polarity)

    def test_action_complement_retains_its_internal_lexical_evidence(self):
        action = self.observe("我爱吃苹果")
        self.assertEqual(action.complement, "吃苹果")
        self.assertEqual([item.surface for item in action.complement_evidence], ["吃", "苹果"])
        self.assertEqual([item.semantic_type for item in action.complement_evidence],
                         ["EAT_ACTION", "FOOD_FRUIT"])

    def test_lexicon_extension_does_not_reach_the_current_composition_rule(self):
        lexicon = ChineseLexicon([LexicalEntry("宇宙", "NOUN", "ABSTRACT_DOMAIN")])
        result = SentenceUnderstandingModel(lexicon).understand("我爱宇宙")
        self.assertEqual(next(t for t in result.tokens if t.surface == "宇宙").semantic_type,
                         "ABSTRACT_DOMAIN")
        self.assertEqual(result.status, "UNKNOWN")
        self.assertEqual(result.frames, ())


if __name__ == "__main__":
    unittest.main()
