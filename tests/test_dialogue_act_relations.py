import unittest

from nca.dialogue_act_relations import (link_dialogue_act_evidence,
                                         bind_replacement_evidence)


class DialogueActRelationTests(unittest.TestCase):
    def cue_trace(self, label="CORRECTION"):
        return {"cues": [{
            "label": label, "matched_text": "不对", "start": 0, "end": 2,
            "rule_id": "explicit-repair-marker",
        }]}

    def test_unique_explicit_resolver_creates_evidence_bound_correction_link(self):
        result = link_dialogue_act_evidence(
            self.cue_trace(),
            {"status": "UNIQUE", "target_source": "turn-1",
             "target_evidence": "植物位于地球。", "subject": "植物",
             "relation": "位于"},
        )
        self.assertEqual(result["status"], "LINKED")
        relation = result["relations"][0]
        self.assertEqual(relation["relation_type"], "CORRECTS")
        self.assertEqual(relation["status"], "RESOLVED")
        self.assertEqual(relation["target"]["source_id"], "turn-1")
        self.assertEqual(relation["target"]["evidence"], "植物位于地球。")

    def test_ambiguous_target_is_preserved_without_selecting_one(self):
        result = link_dialogue_act_evidence(
            self.cue_trace(),
            {"status": "AMBIGUOUS", "candidate_sources": ["turn-2", "turn-1"]},
        )
        self.assertEqual(result["status"], "UNRESOLVED")
        self.assertEqual(result["relations"][0]["status"], "AMBIGUOUS")
        self.assertEqual(result["relations"][0]["candidate_sources"], ["turn-1", "turn-2"])
        self.assertNotIn("target", result["relations"][0])

    def test_incomplete_correction_does_not_create_target(self):
        result = link_dialogue_act_evidence(self.cue_trace(), {"status": "INCOMPLETE"})
        self.assertEqual(result["relations"][0]["status"], "NEEDS_REPLACEMENT")
        self.assertNotIn("target", result["relations"][0])

    def test_unique_status_without_complete_evidence_is_rejected(self):
        result = link_dialogue_act_evidence(
            self.cue_trace(),
            {"status": "UNIQUE", "target_source": "turn-1", "subject": "植物"},
        )
        self.assertEqual(result["relations"][0]["status"], "INVALID_RESOLVER_EVIDENCE")

    def test_non_correction_cues_do_not_create_relations(self):
        result = link_dialogue_act_evidence(self.cue_trace("QUESTION"), {"status": "UNIQUE"})
        self.assertEqual(result["status"], "NO_CORRECTION_CUE")
        self.assertEqual(result["relations"], [])

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(TypeError):
            link_dialogue_act_evidence([], {})
        with self.assertRaises(ValueError):
            link_dialogue_act_evidence({"cues": None}, {})

    def test_replacement_evidence_is_bound_only_to_resolved_relations(self):
        trace = link_dialogue_act_evidence(
            self.cue_trace(),
            {"status": "UNIQUE", "target_source": "turn-1",
             "target_evidence": "猫位于植物。", "subject": "猫",
             "relation": "位于"},
        )
        bound = bind_replacement_evidence(trace, "turn-2", "不对，猫位于动物。")
        self.assertNotIn("replacement", trace["relations"][0])
        self.assertEqual(bound["relations"][0]["replacement"], {
            "source_id": "turn-2", "evidence": "不对，猫位于动物。"})
        with self.assertRaises(ValueError):
            bind_replacement_evidence(trace, "", "新证据")


if __name__ == "__main__":
    unittest.main()
