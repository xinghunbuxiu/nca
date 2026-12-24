import unittest
from nca.answer_organizer import organize_answer


def fact(polarity=True, source="turn:1", evidence="猫需要水。"):
    return {"subject": "猫", "relation": "REQUIRES", "object": "水",
            "polarity": polarity, "evidence": evidence, "source": source}


class AnswerOrganizerTests(unittest.TestCase):
    def test_direct_preserves_original_source_evidence(self):
        item = fact()
        result = organize_answer({"status": "DIRECT", "subject": "猫",
            "relation": "REQUIRES", "object": "水", "polarity": True,
            "proofs": [{"kind": "DIRECT", "polarity": True, "facts": [item]}]})
        self.assertEqual(result["decision"], "ANSWER")
        self.assertEqual(result["provenance"][0]["facts"], [item])

    def test_derived_requires_admitted_typed_lineage(self):
        parents = [fact(source="turn:1", evidence="猫属于动物。"),
                   {**fact(source="turn:2", evidence="动物需要水。"),
                    "subject": "动物", "relation": "REQUIRES"}]
        base = {"status": "DERIVED", "subject": "猫", "relation": "REQUIRES",
                "object": "水", "polarity": True,
                "proofs": [{"kind": "DERIVED", "rule": "IS_A_INHERITS_REQUIRES",
                            "polarity": True, "facts": parents}]}
        blocked = organize_answer({**base, "query_evidence": {
            "path": "DERIVED", "graph_admission": "NOT_ADMITTED", "derivations": []}})
        self.assertEqual(blocked["decision"], "NOT_ADMITTED")
        admitted = organize_answer({**base, "query_evidence": {
            "path": "DERIVED", "graph_admission": "ADMITTED",
            "derivations": [{"derivation_id": "d1", "rule_id": "IS_A_INHERITS_REQUIRES",
                             "rule_version": "1", "parent_refs": []}]}})
        self.assertEqual(admitted["decision"], "ANSWER")
        self.assertEqual(admitted["admitted_derivations"][0]["derivation_id"], "d1")

    def test_conflict_keeps_both_sides_without_selecting_winner(self):
        result = organize_answer({"status": "CONFLICT", "subject": "猫",
            "relation": "REQUIRES", "object": "水", "polarity": None,
            "proofs": [{"kind": "DIRECT", "polarity": True, "facts": [fact()]},
                       {"kind": "DIRECT", "polarity": False,
                        "facts": [fact(False, "turn:2", "猫不需要水。")]}]})
        self.assertEqual(result["decision"], "EXPLAIN_CONFLICT")
        self.assertEqual(len(result["provenance"]), 2)
        self.assertNotIn("polarity", result)

    def test_unknown_and_unsupported_are_distinct(self):
        known_shape = organize_answer({"status": "UNKNOWN", "subject": "猫",
            "relation": "REQUIRES", "object": "水", "polarity": None, "proofs": []})
        unsupported = organize_answer({"status": "UNKNOWN", "subject": None,
            "relation": None, "object": None, "polarity": None, "proofs": [],
            "reason": "unsupported question form"})
        self.assertEqual(known_shape["decision"], "NEEDS_CLARIFICATION")
        self.assertEqual(unsupported["decision"], "UNSUPPORTED")

    def test_malformed_evidence_is_rejected(self):
        with self.assertRaises(ValueError):
            organize_answer({"status": "DIRECT", "subject": "猫",
                "relation": "REQUIRES", "object": "水", "polarity": True,
                "proofs": [{"kind": "DIRECT", "facts": [{"subject": "猫"}]}]})


if __name__ == "__main__":
    unittest.main()
