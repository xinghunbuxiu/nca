import unittest

from experiments.language_realization_129 import (
    Attribute, ChineseLanguageRealizer, Conflict, Entity, Relation,
    RoleBinding, Understanding, Uncertainty,
)


class ChineseLanguageRealizer129Tests(unittest.TestCase):
    def setUp(self):
        self.realizer = ChineseLanguageRealizer()

    def test_simple_agent_action_patient_realizes_as_human_language(self):
        understanding = Understanding(
            "u-eat-1", "COMPLETE",
            entities=(Entity("person", "我"), Entity("fruit", "苹果")),
            relations=(Relation(
                "eat-1", "吃",
                (RoleBinding("agent", "person"), RoleBinding("patient", "fruit")),
                evidence_refs=("source:input-1",),
            ),),
        )
        result = self.realizer.realize(understanding)
        self.assertEqual(result.text, "我吃苹果。")
        self.assertEqual(result.expressed_content_refs, ("eat-1",))
        self.assertEqual(result.omitted_content_refs, ())
        self.assertEqual(result.realization_status, "REALIZED")

    def test_attribute_stays_bound_to_its_entity(self):
        understanding = Understanding(
            "u-green-apple", "COMPLETE",
            entities=(Entity("person", "我"), Entity("fruit", "苹果")),
            relations=(Relation(
                "eat-2", "吃",
                (RoleBinding("agent", "person"), RoleBinding("patient", "fruit")),
            ),),
            attributes=(Attribute("green-1", "fruit", "颜色", "绿色"),),
        )
        result = self.realizer.realize(understanding)
        self.assertEqual(result.text, "我吃绿色的苹果。")
        self.assertIn("green-1", result.expressed_content_refs)

    def test_negation_is_preserved(self):
        understanding = Understanding(
            "u-negated", "COMPLETE",
            entities=(Entity("person", "我"), Entity("fruit", "苹果")),
            relations=(Relation(
                "eat-3", "吃",
                (RoleBinding("agent", "person"), RoleBinding("patient", "fruit")),
                polarity=False,
            ),),
        )
        self.assertEqual(self.realizer.realize(understanding).text, "我不吃苹果。")

    def test_conflicting_attributes_are_not_collapsed_to_one_value(self):
        understanding = Understanding(
            "u-conflict", "AMBIGUOUS",
            entities=(Entity("fruit", "苹果"),),
            attributes=(Attribute("green-2", "fruit", "颜色", "绿色"),),
            conflicts=(Conflict(
                "color-conflict", "fruit", "颜色", ("绿色", "红色"),
                evidence_refs=("obs:green", "memory:red"),
            ),),
        )
        result = self.realizer.realize(understanding)
        self.assertEqual(result.text, "苹果的颜色存在冲突：绿色或红色。")
        self.assertIn("color-conflict", result.expressed_content_refs)
        self.assertNotIn("green-2", result.expressed_content_refs)
        self.assertIn("CONFLICT", result.uncertainty_markers)

    def test_partial_understanding_keeps_uncertainty_visible(self):
        understanding = Understanding(
            "u-partial", "PARTIAL",
            entities=(Entity("person", "我"), Entity("fruit", "苹果")),
            relations=(Relation(
                "eat-4", "吃",
                (RoleBinding("agent", "person"), RoleBinding("patient", "fruit")),
            ),),
            uncertainties=(Uncertainty("unknown-role", "苹果是否已经吃完"),),
        )
        result = self.realizer.realize(understanding)
        self.assertIn("我吃苹果。", result.text)
        self.assertIn("尚不清楚：苹果是否已经吃完。", result.text)
        self.assertIn("PARTIAL", result.uncertainty_markers)
        self.assertEqual(result.realization_status, "REALIZED")

    def test_unknown_does_not_invent_a_semantic_statement(self):
        understanding = Understanding("u-unknown", "UNKNOWN")
        result = self.realizer.realize(understanding)
        self.assertEqual(result.text, "我目前无法理解这部分内容。")
        self.assertEqual(result.expressed_content_refs, ())
        self.assertEqual(result.realization_status, "PARTIAL_REALIZATION")

    def test_unsupported_predicate_is_not_guessed(self):
        understanding = Understanding(
            "u-unsupported", "COMPLETE",
            entities=(Entity("person", "我"), Entity("planet", "火星")),
            relations=(Relation(
                "sing-1", "唱歌",
                (RoleBinding("agent", "person"), RoleBinding("patient", "planet")),
            ),),
        )
        result = self.realizer.realize(understanding)
        self.assertEqual(result.realization_status, "UNREALIZABLE")
        self.assertEqual(result.expressed_content_refs, ())
        self.assertEqual(result.omitted_content_refs, ("sing-1",))

    def test_relation_role_binding_is_validated_before_realization(self):
        with self.assertRaises(ValueError):
            Understanding(
                "u-bad-role", "COMPLETE",
                entities=(Entity("person", "我"),),
                relations=(Relation(
                    "eat-bad", "吃",
                    (RoleBinding("agent", "person"), RoleBinding("patient", "missing")),
                ),),
            )

    def test_same_input_is_deterministic(self):
        understanding = Understanding(
            "u-repeat", "COMPLETE",
            entities=(Entity("person", "我"), Entity("fruit", "苹果")),
            relations=(Relation(
                "eat-5", "吃",
                (RoleBinding("agent", "person"), RoleBinding("patient", "fruit")),
            ),),
        )
        first = self.realizer.realize(understanding)
        second = self.realizer.realize(understanding)
        self.assertEqual(first, second)

    def test_realizer_does_not_mutate_source_understanding(self):
        understanding = Understanding(
            "u-immutable", "COMPLETE",
            entities=(Entity("person", "我"), Entity("fruit", "苹果")),
            relations=(Relation(
                "eat-6", "吃",
                (RoleBinding("agent", "person"), RoleBinding("patient", "fruit")),
            ),),
        )
        before = repr(understanding)
        self.realizer.realize(understanding)
        self.assertEqual(repr(understanding), before)


if __name__ == "__main__":
    unittest.main()
