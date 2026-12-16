import unittest

from experiments.frame_role_structure_120 import observe


class FrameRoleStructure120Tests(unittest.TestCase):
    def test_affective_relation_keeps_experiencer_relation_target(self):
        item = observe("我爱你")
        self.assertEqual(item.frame_kind, "AFFECTIVE_RELATION")
        self.assertEqual(item.role_names, ("experiencer", "relation", "target"))
        self.assertEqual(item.role_values, ("我", "爱", "你"))

    def test_action_keeps_agent_patient_without_inventing_relation_role(self):
        item = observe("我帮助你")
        self.assertEqual(item.frame_kind, "ACTION")
        self.assertEqual(item.role_names, ("agent", "patient"))
        self.assertEqual(item.role_values, ("我", "你"))

    def test_state_keeps_experiencer_and_state(self):
        item = observe("我很高兴")
        self.assertEqual(item.frame_kind, "STATE")
        self.assertEqual(item.role_names, ("experiencer", "state"))
        self.assertEqual(item.role_values, ("我", "高兴"))

    def test_three_constructions_do_not_share_the_same_role_signature(self):
        signatures = {observe(sentence).structural_signature for sentence in ("我爱你", "我帮助你", "我很高兴")}
        self.assertEqual(len(signatures), 3)

    def test_action_aspect_is_not_confused_with_role_structure(self):
        item = observe("她帮助过他")
        self.assertEqual(item.role_names, ("agent", "patient"))
        self.assertEqual(item.aspect, "EXPERIENTIAL_ASPECT")

    def test_negation_is_separate_from_role_structure(self):
        positive = observe("我爱你")
        negative = observe("我不爱你")
        self.assertEqual(positive.role_names, negative.role_names)
        self.assertTrue(positive.polarity)
        self.assertFalse(negative.polarity)


if __name__ == "__main__":
    unittest.main()