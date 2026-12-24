import tempfile
import unittest
from pathlib import Path
from nca.dialogue import DialogueSession

class DialogueSessionTests(unittest.TestCase):
    def session(self): return DialogueSession("test-session")

    def test_preserves_unparsed_user_input(self):
        s=self.session(); r=s.respond("今天我想聊聊植物。")
        self.assertEqual(r["route"],"OBSERVATION")
        self.assertEqual(r["observation_count"],1)
        self.assertEqual(s.record.observations[0].content,"今天我想聊聊植物。")
        self.assertEqual(r["knowledge_count"],0)
        self.assertIn("保留",r["reply"])

    def test_learns_fact_then_answers_in_later_turn(self):
        s=self.session(); self.assertEqual(s.respond("植物需要水。")["knowledge_count"],1)
        r=s.respond("植物需要水吗？")
        self.assertEqual(r["route"],"QUESTION")
        self.assertEqual(r["cognition"]["status"],"DIRECT")
        self.assertIn("是",r["reply"])
        self.assertEqual(r["turn_count"],4)

    def test_unknown_question_is_not_fabricated(self):
        r=self.session().respond("火星需要水吗？")
        self.assertEqual(r["cognition"]["status"],"UNKNOWN")
        self.assertIn("未知",r["reply"])

    def test_conflicting_evidence_is_reported(self):
        s=self.session(); s.respond("植物需要水。"); s.respond("植物不需要水。")
        r=s.respond("植物需要水吗？")
        self.assertEqual(r["cognition"]["status"],"CONFLICT")
        self.assertIn("冲突",r["reply"])

    def test_ambiguous_and_reported_inputs_are_preserved_not_promoted(self):
        s=self.session(); a=s.respond("它们是汉字。"); b=s.respond("据说火星有生命。")
        self.assertEqual(a["intent_status"],"AMBIGUOUS")
        self.assertEqual(b["intent_status"],"REPORTED")
        self.assertEqual(len(s.cycle.memory.facts),0)
        self.assertEqual(len(s.record.observations),2)

    def test_turns_are_linked_and_sequential(self):
        s=self.session(); r=s.respond("植物属于生物。")
        self.assertEqual(s.turns[0]["turn_id"],r["user_turn_id"])
        self.assertEqual(s.turns[1]["reply_to"],s.turns[0]["turn_id"])
        self.assertEqual([t["sequence"] for t in s.turns],[1,2])

    def test_snapshot_restore_continues_session(self):
        s=self.session(); s.respond("植物属于生物。")
        restored=DialogueSession.restore(s.snapshot())
        r=restored.respond("植物属于生物吗？")
        self.assertEqual(r["cognition"]["status"],"DIRECT")
        self.assertEqual(len(restored.record.observations),2)

    def test_save_load_preserves_turns_and_knowledge(self):
        s=self.session(); s.respond("树属于植物。")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"session"/"state.json"; s.save(p); restored=DialogueSession.load(p)
        self.assertEqual(restored.snapshot(),s.snapshot())
        self.assertEqual(restored.respond("树属于植物吗？")["cognition"]["status"],"DIRECT")

    def test_empty_input_does_not_append_turn(self):
        s=self.session()
        with self.assertRaises(ValueError): s.respond("  ")
        self.assertEqual(s.turns,[])
        self.assertEqual(s.record.observations,())

if __name__=="__main__": unittest.main()
