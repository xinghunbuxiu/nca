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

    def test_response_exposes_overlapping_dialogue_act_cues(self):
        result = self.session().respond("不对，另外植物可能需要水吗？")
        trace = result["dialogue_act_trace"]
        self.assertEqual(trace["status"], "OVERLAPPING_CUES")
        self.assertIn("CORRECTION", trace["labels"])
        self.assertIn("SUPPLEMENT", trace["labels"])
        self.assertIn("UNCERTAINTY", trace["labels"])
        self.assertIn("QUESTION", trace["labels"])
        self.assertIn("surface cues only", trace["interpretation"])

    def test_correction_cue_links_only_to_unique_resolver_evidence(self):
        session = self.session()
        first = session.respond("猫位于植物。")
        result = session.respond("不对，猫位于动物。")
        relations = result["dialogue_act_relations"]
        self.assertEqual(relations["status"], "LINKED")
        self.assertEqual(relations["relations"][0]["status"], "RESOLVED")
        self.assertEqual(
            relations["relations"][0]["target"]["source_id"], first["user_turn_id"])
        self.assertEqual(relations["relations"][0]["replacement"]["source_id"],
                         result["user_turn_id"])
        self.assertEqual(relations["relations"][0]["replacement"]["evidence"],
                         "不对，猫位于动物。")
        self.assertEqual(result["correction_resolution"]["replacement_source"],
                         result["user_turn_id"])

    def test_unresolved_correction_cue_does_not_invent_a_target(self):
        result = self.session().respond("不对。")
        relations = result["dialogue_act_relations"]
        self.assertEqual(relations["status"], "UNRESOLVED")
        self.assertEqual(relations["relations"][0]["status"], "NEEDS_REPLACEMENT")
        self.assertNotIn("target", relations["relations"][0])

    def test_two_turn_repair_links_cue_target_and_replacement(self):
        session = self.session()
        original = session.respond("猫位于植物。")
        cue = session.respond("不对。")
        self.assertEqual(cue["cognition"]["status"], "NEEDS_REPLACEMENT")
        self.assertEqual(session.pending_dialogue_repair["cue_turn_id"], cue["user_turn_id"])
        repaired = session.respond("猫位于动物。")
        self.assertEqual(repaired["cognition"]["status"], "FACT_REVISED")
        self.assertEqual(len(session.cycle.memory.revisions), 1)
        self.assertEqual(session.cycle.memory.query("猫", "位于")["answer"], "动物")
        relation = repaired["dialogue_act_relations"]["relations"][0]
        self.assertEqual(relation["status"], "RESOLVED")
        self.assertEqual(relation["cue_source_id"], cue["user_turn_id"])
        self.assertEqual(relation["target"]["source_id"], original["user_turn_id"])
        self.assertEqual(relation["replacement"]["source_id"], repaired["user_turn_id"])
        self.assertIsNone(session.pending_dialogue_repair)

    def test_pending_two_turn_repair_survives_snapshot_restore(self):
        session = self.session()
        session.respond("猫位于植物。")
        cue = session.respond("不对。")
        restored = DialogueSession.restore(session.snapshot())
        self.assertEqual(restored.pending_dialogue_repair["cue_turn_id"], cue["user_turn_id"])
        repaired = restored.respond("猫位于动物。")
        self.assertEqual(repaired["cognition"]["status"], "FACT_REVISED")
        relation = repaired["dialogue_act_relations"]["relations"][0]
        self.assertEqual(relation["cue_source_id"], cue["user_turn_id"])
        self.assertEqual(relation["replacement"]["source_id"], repaired["user_turn_id"])

    def test_snapshot_rejects_forged_pending_repair_cue_trace(self):
        session = self.session()
        session.respond("猫位于植物。")
        session.respond("不对。")
        payload = session.snapshot()
        payload["pending_dialogue_repair"]["cue_trace"]["labels"] = ["CORRECTION", "QUESTION"]
        with self.assertRaisesRegex(ValueError, "cue trace must match its immutable text"):
            DialogueSession.restore(payload)

    def test_two_turn_repair_abstains_when_multiple_targets_match(self):
        session = self.session()
        session.respond("猫位于植物。")
        session.respond("猫位于生物。")
        session.respond("不对。")
        result = session.respond("猫位于动物。")
        self.assertEqual(result["cognition"]["status"], "PENDING_DIALOGUE_REPAIR_AMBIGUOUS")
        self.assertEqual(len(session.cycle.memory.revisions), 0)
        self.assertEqual(session.cycle.memory.query("猫", "位于")["status"], "CONFLICT")
        self.assertIsNotNone(session.pending_dialogue_repair)

    def test_pending_repair_does_not_swallow_unrelated_new_facts(self):
        session = self.session()
        session.respond("猫位于植物。")
        session.respond("不对。")
        result = session.respond("狗需要水。")
        self.assertEqual(result["knowledge_count"], 2)
        self.assertEqual(session.cycle.memory.query("狗", "REQUIRES")["answer"], "水")
        self.assertIsNotNone(session.pending_dialogue_repair)
        self.assertEqual(len(session.cycle.memory.revisions), 0)

    def test_pending_repair_rejects_unchanged_replacement_without_revision(self):
        session = self.session()
        session.respond("猫位于植物。")
        session.respond("不对。")
        result = session.respond("猫位于植物。")
        self.assertEqual(result["cognition"]["status"], "PENDING_DIALOGUE_REPAIR_NO_CHANGE")
        self.assertEqual(len(session.cycle.memory.revisions), 0)
        self.assertIsNotNone(session.pending_dialogue_repair)

    def test_dialogue_repair_registry_persists_completed_evidence_chain(self):
        session = self.session()
        original = session.respond("猫位于植物。")
        cue = session.respond("不对。")
        self.assertEqual(len(session.repair_registry.pending()), 1)
        repaired = session.respond("猫位于动物。")
        episodes = session.repair_registry.episodes
        self.assertEqual(len(episodes), 1)
        self.assertEqual(episodes[0]["status"], "COMPLETED")
        self.assertEqual(episodes[0]["cue_turn_id"], cue["user_turn_id"])
        self.assertEqual(episodes[0]["replacement_turn_id"], repaired["user_turn_id"])
        self.assertEqual(episodes[0]["candidate_target_refs"][0]["source"], original["user_turn_id"])
        self.assertEqual(session.repair_registry.pending(), [])
        restored = DialogueSession.restore(session.snapshot())
        self.assertEqual(restored.repair_registry.snapshot(), session.repair_registry.snapshot())

    def test_restore_rejects_fact_evidence_not_found_in_immutable_source_turn(self):
        session = self.session()
        session.respond("猫位于植物。")
        payload = session.snapshot()
        payload["cognitive_cycle"]["facts"][0]["evidence"] = "猫位于动物。"
        payload["context_focus"] = None
        payload["topic_contexts"] = {}
        with self.assertRaisesRegex(ValueError, "exact span of its immutable source turn"):
            DialogueSession.restore(payload)

    def test_restore_rejects_session_local_fact_with_missing_source_turn(self):
        session = self.session()
        session.respond("猫位于植物。")
        payload = session.snapshot()
        payload["cognitive_cycle"]["facts"][0]["source"] = "test-session:turn:99"
        payload["context_focus"] = None
        payload["topic_contexts"] = {}
        with self.assertRaisesRegex(ValueError, "must reference an immutable user turn"):
            DialogueSession.restore(payload)

    def test_restore_rejects_completed_repair_not_bound_to_fact_revision(self):
        session = self.session()
        session.respond("猫位于植物。")
        session.respond("不对。")
        session.respond("猫位于动物。")
        payload = session.snapshot()
        episode = payload["repair_registry"]["episodes"][0]
        episode["candidate_target_refs"][0]["source"] = "forged-source"
        completion = payload["repair_registry"]["events"][-1]
        completion["payload"]["candidate_target_refs"][0]["source"] = "forged-source"
        with self.assertRaisesRegex(ValueError, "one-to-one to archived fact revisions"):
            DialogueSession.restore(payload)

    def test_restore_rejects_completed_repair_with_non_user_or_out_of_order_replacement(self):
        session = self.session()
        session.respond("猫位于植物。")
        cue = session.respond("不对。")
        repaired = session.respond("猫位于动物。")
        payload = session.snapshot()
        episode = payload["repair_registry"]["episodes"][0]
        completion = payload["repair_registry"]["events"][-1]
        episode["replacement_turn_id"] = cue["user_turn_id"]
        completion["payload"]["replacement_turn_id"] = cue["user_turn_id"]
        with self.assertRaisesRegex(ValueError, "ordered immutable user-turn pair"):
            DialogueSession.restore(payload)

    def test_restore_rejects_completed_repair_evidence_not_equal_to_user_turn(self):
        session = self.session()
        session.respond("猫位于植物。")
        session.respond("不对。")
        session.respond("猫位于动物。")
        payload = session.snapshot()
        episode = payload["repair_registry"]["episodes"][0]
        completion = payload["repair_registry"]["events"][-1]
        episode["replacement_evidence"] = "猫位于哺乳动物。"
        completion["payload"]["replacement_evidence"] = "猫位于哺乳动物。"
        with self.assertRaisesRegex(ValueError, "ordered immutable user-turn pair"):
            DialogueSession.restore(payload)

    def test_multiple_open_repairs_require_explicit_episode_selection(self):
        session = self.session()
        session.respond("猫位于植物。")
        first_cue = session.respond("不对。")
        second_cue = session.respond("不对。")
        self.assertEqual(len(session.repair_registry.pending()), 2)
        result = session.respond("猫位于动物。")
        self.assertEqual(result["cognition"]["status"], "NEEDS_REPAIR_EPISODE_SELECTION")
        self.assertEqual(len(session.cycle.memory.revisions), 0)
        self.assertEqual(session.cycle.memory.query("猫", "位于")["answer"], "植物")
        self.assertEqual(result["cognition"]["pending_cue_turn_ids"],
                         [first_cue["user_turn_id"], second_cue["user_turn_id"]])
        self.assertEqual(len(session.repair_registry.pending()), 2)
        restored = DialogueSession.restore(session.snapshot())
        self.assertEqual(len(restored.repair_registry.pending()), 2)
        self.assertEqual(restored.repair_registry.snapshot(), session.repair_registry.snapshot())

    def test_topic_switch_preserves_selected_pending_repair_episode(self):
        session = self.session()
        session.respond("植物需要水。")
        session.respond("猫属于动物。")
        cue = session.respond("不对。")
        recalled = session.respond("回到猫")
        self.assertEqual(recalled["route"], "TOPIC_RECALL")
        self.assertEqual(recalled["cognition"]["subject"], "猫")
        self.assertEqual(session.pending_dialogue_repair["cue_turn_id"], cue["user_turn_id"])
        repaired = session.respond("猫属于哺乳动物。")
        self.assertEqual(repaired["cognition"]["status"], "FACT_REVISED")
        self.assertEqual(session.repair_registry.episodes[0]["status"], "COMPLETED")

    def test_explicit_ordinal_correction_coexists_with_multiple_pending_repairs(self):
        session = self.session()
        session.respond("植物需要水。")
        session.respond("猫属于动物。")
        session.respond("不对。")
        session.respond("不对。")
        self.assertIsNone(session.pending_dialogue_repair)
        target = session.respond("第1条事实不对")
        self.assertEqual(target["cognition"]["status"], "CORRECTION_TARGET_PENDING")
        restored = DialogueSession.restore(session.snapshot())
        self.assertIsNone(restored.pending_dialogue_repair)
        self.assertEqual(len(restored.repair_registry.pending()), 2)
        repaired = restored.respond("植物不需要水。")
        self.assertEqual(repaired["cognition"]["status"], "FACT_REVISED")
        self.assertEqual([item["status"] for item in session.repair_registry.pending()],
                         ["OPEN", "OPEN"])
        self.assertIsNone(session.pending_dialogue_repair)
        self.assertEqual(restored.cycle.memory.query("植物", "REQUIRES")["answer"], "不是水")

    def test_unrelated_fact_is_ingested_while_multiple_repairs_are_pending(self):
        session = self.session()
        session.respond("猫位于植物。")
        session.respond("不对。")
        session.respond("不对。")
        result = session.respond("狗需要水。")
        self.assertEqual(result["route"], "OBSERVATION")
        self.assertEqual(result["cognition"]["new_fact_count"], 1)
        self.assertEqual(session.cycle.memory.query("狗", "REQUIRES")["answer"], "水")
        self.assertEqual(len(session.repair_registry.pending()), 2)
        self.assertIsNone(session.pending_dialogue_repair)

    def test_repair_registry_rejects_cue_evidence_not_bound_to_dialogue_turn(self):
        session = self.session()
        session.respond("不对。")
        payload = session.snapshot()
        payload["repair_registry"]["episodes"][0]["cue_text"] = "另一个纠错请求。"
        with self.assertRaisesRegex(ValueError, "event history|immutable dialogue evidence|opening event"):
            DialogueSession.restore(payload)

    def test_explicit_episode_selection_resolves_multiple_pending_repairs_separately(self):
        session = self.session()
        session.respond("猫位于植物。")
        first_cue = session.respond("不对。")
        second_cue = session.respond("不对。")
        self.assertIsNone(session.pending_dialogue_repair)
        selected = session.respond("选择第1个待处理纠错事件")
        self.assertEqual(selected["route"], "REPAIR_EPISODE_SELECTION")
        self.assertEqual(selected["cognition"]["status"], "REPAIR_EPISODE_SELECTED")
        self.assertEqual(session.pending_dialogue_repair["cue_turn_id"], first_cue["user_turn_id"])
        restored = DialogueSession.restore(session.snapshot())
        self.assertEqual(restored.pending_dialogue_repair["cue_turn_id"], first_cue["user_turn_id"])
        first_repair = restored.respond("猫位于动物。")
        self.assertEqual(first_repair["cognition"]["status"], "FACT_REVISED")
        self.assertEqual(restored.repair_registry.episodes[0]["status"], "COMPLETED")
        self.assertEqual(restored.pending_dialogue_repair["cue_turn_id"], second_cue["user_turn_id"])
        second_repair = restored.respond("猫位于哺乳动物。")
        self.assertEqual(second_repair["cognition"]["status"], "FACT_REVISED")
        self.assertEqual([item["status"] for item in restored.repair_registry.episodes],
                         ["COMPLETED", "COMPLETED"])
        self.assertEqual(restored.repair_registry.pending(), [])

    def test_ambiguous_dialogue_repair_episode_can_be_retried_without_losing_candidates(self):
        session = self.session()
        session.respond("猫位于植物。")
        session.respond("猫位于生物。")
        cue = session.respond("不对。")
        first = session.respond("猫位于动物。")
        self.assertEqual(first["cognition"]["status"], "PENDING_DIALOGUE_REPAIR_AMBIGUOUS")
        episode = session.repair_registry.episodes[0]
        self.assertEqual(episode["status"], "AMBIGUOUS")
        self.assertEqual(len(episode["candidate_target_refs"]), 2)
        second = session.respond("猫位于动物。")
        self.assertEqual(second["cognition"]["status"], "PENDING_DIALOGUE_REPAIR_AMBIGUOUS")
        self.assertEqual(len(session.repair_registry.episodes[0]["event_ids"]), 3)
        self.assertEqual(session.repair_registry.episodes[0]["cue_turn_id"], cue["user_turn_id"])
        self.assertEqual(len(session.cycle.memory.revisions), 0)

    def test_no_change_episode_can_later_complete_with_a_changed_replacement(self):
        session = self.session()
        session.respond("猫位于植物。")
        cue = session.respond("不对。")
        unchanged = session.respond("猫位于植物。")
        self.assertEqual(unchanged["cognition"]["status"], "PENDING_DIALOGUE_REPAIR_NO_CHANGE")
        self.assertEqual(session.repair_registry.episodes[0]["status"], "NO_CHANGE")
        repaired = session.respond("猫位于动物。")
        self.assertEqual(repaired["cognition"]["status"], "FACT_REVISED")
        self.assertEqual(session.repair_registry.episodes[0]["status"], "COMPLETED")
        self.assertEqual(session.repair_registry.episodes[0]["cue_turn_id"], cue["user_turn_id"])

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

    def test_summary_task_reports_known_facts_and_unparsed_observations(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("今天想讨论植物的生长。")
        result=s.respond("总结一下")
        self.assertEqual(result["route"],"TASK")
        self.assertEqual(result["cognition"]["status"],"COMPLETED")
        self.assertIn("植物—REQUIRES—水",result["reply"])
        self.assertEqual(result["cognition"]["unresolved_observation_count"],1)

    def test_comparison_task_uses_only_recorded_subject_facts(self):
        s=self.session()
        s.respond("猫属于动物。")
        s.respond("狗属于动物。")
        s.respond("猫需要水。")
        result=s.respond("比较猫和狗")
        self.assertEqual(result["route"],"TASK")
        self.assertEqual(result["cognition"]["status"],"COMPLETED")
        self.assertEqual(len(result["cognition"]["shared"]),1)
        self.assertIn("猫独有记录：REQUIRES 水",result["reply"])

    def test_comparison_task_abstains_when_one_side_is_unknown(self):
        s=self.session()
        s.respond("猫属于动物。")
        result=s.respond("比较猫和独角兽")
        self.assertEqual(result["cognition"]["status"],"INSUFFICIENT_EVIDENCE")
        self.assertIn("不会推测",result["reply"])

    def test_explanation_task_returns_auditable_proof_chain(self):
        s=self.session()
        s.respond("猫属于哺乳动物。")
        s.respond("哺乳动物需要水。")
        result=s.respond("解释为什么猫需要水")
        self.assertEqual(result["route"],"TASK")
        self.assertEqual(result["cognition"]["status"],"DERIVED")
        self.assertIn("猫—IS_A—哺乳动物",result["reply"])
        self.assertIn("哺乳动物—REQUIRES—水",result["reply"])

    def test_explanation_task_does_not_invent_missing_reason(self):
        result=self.session().respond("解释为什么火星需要水")
        self.assertEqual(result["cognition"]["status"],"UNKNOWN")
        self.assertIn("不编造原因",result["reply"])

    def test_empty_input_does_not_append_turn(self):
        s=self.session()
        with self.assertRaises(ValueError): s.respond("  ")
        self.assertEqual(s.turns,[])
        self.assertEqual(s.record.observations,())

    def test_snapshot_rejects_forged_assistant_reply_target(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("猫属于动物。")
        payload=s.snapshot()
        payload["turns"][3]["reply_to"]=payload["turns"][0]["turn_id"]
        with self.assertRaisesRegex(ValueError,"immediately preceding user turn"):
            DialogueSession.restore(payload)

    def test_snapshot_rejects_duplicate_turn_ids(self):
        s=self.session()
        s.respond("植物需要水。")
        payload=s.snapshot()
        payload["turns"][1]["turn_id"]=payload["turns"][0]["turn_id"]
        with self.assertRaisesRegex(ValueError,"turn ids must be unique"):
            DialogueSession.restore(payload)

    def test_snapshot_rejects_non_alternating_turn_speakers(self):
        s=self.session()
        s.respond("植物需要水。")
        payload=s.snapshot()
        payload["turns"][1]["speaker"]="user"
        with self.assertRaisesRegex(ValueError,"must alternate"):
            DialogueSession.restore(payload)

    def test_snapshot_rejects_user_turn_with_reply_target(self):
        s=self.session()
        s.respond("植物需要水。")
        payload=s.snapshot()
        payload["turns"][0]["reply_to"]="forged:turn:0"
        with self.assertRaisesRegex(ValueError,"user turns must not reply"):
            DialogueSession.restore(payload)

    def test_snapshot_rejects_incomplete_user_assistant_pair(self):
        s=self.session()
        s.respond("植物需要水。")
        payload=s.snapshot()
        payload["turns"].pop()
        with self.assertRaisesRegex(ValueError,"complete user/assistant turn pairs"):
            DialogueSession.restore(payload)

    def test_resolves_pronoun_from_immediately_preceding_single_subject_fact(self):
        s=self.session()
        s.respond("植物需要水。")
        result=s.respond("它需要水吗？")
        self.assertEqual(result["context_resolution"]["status"],"RESOLVED")
        self.assertEqual(result["context_resolution"]["subject"],"植物")
        self.assertEqual(result["cognition"]["status"],"DIRECT")
        self.assertIn("植物",result["reply"])
        trace = result["cognition"]["answer_organization"]["context"]
        self.assertEqual(trace["decision"], "CONTINUE_QUERY")
        self.assertEqual(trace["original_question"], "它需要水吗？")
        self.assertEqual(trace["normalized_question"], "植物需要水吗？")
        self.assertEqual(trace["anchor_turn_id"], s.turns[0]["turn_id"])
        self.assertEqual(s.record.observations[-1].content,"它需要水吗？")

    def test_asks_clarification_when_previous_turn_has_multiple_subjects(self):
        s=self.session()
        s.respond("猫和狗都属于动物。")
        result=s.respond("它们属于动物吗？")
        self.assertEqual(result["context_resolution"]["status"],"NEEDS_CONTEXT")
        self.assertEqual(result["cognition"]["status"],"NEEDS_CONTEXT")
        self.assertIn("明确指出",result["reply"])
        self.assertEqual(result["cognition"]["answer_organization"]["decision"], "NEEDS_CLARIFICATION")
        self.assertEqual(result["cognition"]["answer_organization"]["candidate_subjects"], ["狗", "猫"])

    def test_user_clarification_resumes_original_anaphoric_question(self):
        s=self.session()
        s.respond("猫和狗都属于动物。")
        asked=s.respond("它们属于动物吗？")
        self.assertEqual(asked["cognition"]["status"], "NEEDS_CONTEXT")
        self.assertIsNotNone(s.pending_clarification)
        resolved=s.respond("我指猫")
        self.assertEqual(resolved["route"], "CLARIFICATION_RESOLVED")
        self.assertEqual(resolved["context_resolution"]["resolution_mode"], "USER_CLARIFICATION")
        self.assertEqual(resolved["cognition"]["status"], "DIRECT")
        self.assertEqual(resolved["cognition"]["subject"], "猫")
        self.assertEqual(resolved["cognition"]["context_resolution"]["question"], "猫属于动物吗？")
        self.assertIsNone(s.pending_clarification)

    def test_pending_clarification_survives_snapshot_restore(self):
        s=self.session()
        s.respond("猫和狗都属于动物。")
        s.respond("它们属于动物吗？")
        restored=DialogueSession.restore(s.snapshot())
        self.assertEqual(restored.pending_clarification["original_question"], "它们属于动物吗？")
        resolved=restored.respond("指的是狗")
        self.assertEqual(resolved["route"], "CLARIFICATION_RESOLVED")
        self.assertEqual(resolved["cognition"]["subject"], "狗")
        self.assertIsNone(restored.pending_clarification)
    def test_does_not_reuse_stale_subject_after_unparsed_turn(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("今天天气不错。")
        result=s.respond("它需要水吗？")
        self.assertEqual(result["context_resolution"]["status"],"NEEDS_CONTEXT")
        self.assertEqual(result["cognition"]["status"],"NEEDS_CONTEXT")



    def test_resolved_subject_carries_across_consecutive_anaphoric_followups(self):
        s=self.session()
        s.respond("植物需要水。")
        first=s.respond("它需要水吗？")
        second=s.respond("它需要水吗？")
        self.assertEqual(first["context_resolution"]["status"],"RESOLVED")
        self.assertEqual(second["context_resolution"]["status"],"RESOLVED")
        self.assertEqual(second["context_resolution"]["resolution_mode"],"CARRIED_FOCUS")
        self.assertEqual(second["cognition"]["status"],"DIRECT")

    def test_context_focus_is_cleared_by_unrelated_unresolved_turn(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("它需要水吗？")
        s.respond("今天天气不错。")
        result=s.respond("它需要水吗？")
        self.assertEqual(result["context_resolution"]["status"],"NEEDS_CONTEXT")

    def test_explicit_topic_recall_switches_between_known_subjects(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("猫属于动物。")
        recalled=s.respond("回到植物")
        self.assertEqual(recalled["route"],"TOPIC_RECALL")
        self.assertEqual(recalled["cognition"]["status"],"TOPIC_SELECTED")
        self.assertEqual(recalled["cognition"]["subject"],"植物")
        self.assertEqual(recalled["topic_resolution"]["status"],"SELECTED")
        self.assertEqual(recalled["topic_resolution"]["anchor_turn_id"],s.turns[0]["turn_id"])
        followup=s.respond("它需要水吗？")
        self.assertEqual(followup["context_resolution"]["status"],"RESOLVED")
        self.assertEqual(followup["context_resolution"]["subject"],"植物")
        self.assertEqual(followup["cognition"]["status"],"DIRECT")
        recalled_again=s.respond("继续说猫")
        self.assertEqual(recalled_again["route"],"TOPIC_RECALL")
        cat_followup=s.respond("它属于动物吗？")
        self.assertEqual(cat_followup["context_resolution"]["subject"],"猫")
        self.assertEqual(cat_followup["cognition"]["status"],"DIRECT")

    def test_topic_switch_restores_selected_object_and_fact_focus(self):
        s=self.session()
        s.respond("植物需要水。植物位于地球。")
        s.respond("回到植物")
        s.respond("选择主题内对象地球")
        self.assertEqual(s.context_focus["object_focus"]["object"],"地球")
        s.respond("猫属于动物。")
        s.respond("回到猫")
        self.assertIsNone(s.context_focus.get("object_focus"))
        s.respond("回到植物")
        self.assertEqual(s.context_focus["object_focus"]["object"],"地球")
        result=s.respond("这个对象有哪些事实？")
        self.assertEqual(result["cognition"]["status"],"DIRECT_TOPIC_OBJECT_FACTS")
        self.assertEqual(result["cognition"]["object"],"地球")

    def test_topic_context_registry_survives_snapshot_and_rejects_stale_refs(self):
        s=self.session()
        s.respond("植物需要水。植物位于地球。")
        s.respond("回到植物")
        s.respond("选择主题内对象地球")
        s.respond("猫属于动物。")
        payload=s.snapshot()
        restored=DialogueSession.restore(payload)
        restored.respond("回到植物")
        self.assertEqual(restored.context_focus["object_focus"]["object"],"地球")
        forged=s.snapshot()
        forged["topic_contexts"]["植物"]["fact_refs"][0]["object"]="火星"
        with self.assertRaisesRegex(ValueError,"stale or invalid evidence"):
            DialogueSession.restore(forged)

    def test_topic_recall_exposes_only_active_evidence_at_selected_anchor(self):
        s=self.session()
        original=s.respond("植物需要水。")
        s.respond("不对，植物需要阳光。")
        s.respond("猫属于动物。")
        recalled=s.respond("回到植物")
        self.assertEqual(recalled["topic_resolution"]["status"],"SELECTED")
        self.assertEqual(recalled["topic_resolution"]["anchor_turn_id"],s.turns[2]["turn_id"])
        evidence=recalled["topic_resolution"]["active_evidence"]
        self.assertEqual(len(evidence),1)
        self.assertEqual(evidence[0]["object"],"阳光")
        self.assertEqual(evidence[0]["source"],s.turns[2]["turn_id"])
        self.assertNotEqual(evidence[0]["source"],original["user_turn_id"])

    def test_topic_context_stores_exact_active_fact_references(self):
        s=self.session()
        entered=s.respond("植物需要水。植物位于地球。")
        selected=s.respond("回到植物")
        refs=selected["topic_resolution"]["active_evidence"]
        self.assertGreaterEqual(len(refs),1)
        self.assertTrue(all(ref["subject"]=="植物" for ref in refs))
        self.assertTrue(all(ref["source"]==entered["user_turn_id"] for ref in refs))
        self.assertEqual(s.context_focus["fact_refs"],refs)

    def test_topic_recall_aggregates_active_facts_across_multiple_turns(self):
        s=self.session()
        first=s.respond("植物需要水。")
        second=s.respond("植物位于地球。")
        s.respond("猫属于动物。")
        recalled=s.respond("回到植物")
        evidence=recalled["topic_resolution"]["active_evidence"]
        self.assertEqual(len(evidence),2)
        self.assertEqual({item["source"] for item in evidence},
                         {first["user_turn_id"],second["user_turn_id"]})
        self.assertEqual({item["relation"] for item in evidence},
                         {"REQUIRES","位于"})
        self.assertEqual(s.context_focus["fact_refs"],evidence)
        restored=DialogueSession.restore(s.snapshot())
        self.assertEqual(len(restored.context_focus["fact_refs"]),2)

    def test_snapshot_rejects_incomplete_topic_fact_reference_set(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("植物位于地球。")
        s.respond("回到植物")
        payload=s.snapshot()
        payload["context_focus"]["fact_refs"].pop()
        with self.assertRaisesRegex(ValueError,"active subject evidence"):
            DialogueSession.restore(payload)

    def test_snapshot_rejects_tampered_topic_fact_reference(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("回到植物")
        payload=s.snapshot()
        payload["context_focus"]["fact_refs"][0]["object"]="伪造对象"
        with self.assertRaisesRegex(ValueError,"active subject evidence"):
            DialogueSession.restore(payload)

    def test_topic_recall_provenance_survives_snapshot_restore(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("猫属于动物。")
        selected=s.respond("回到植物")
        restored=DialogueSession.restore(s.snapshot())
        self.assertEqual(restored.context_focus["subject"],"植物")
        self.assertEqual(restored.context_focus["anchor_turn_id"],
                         selected["topic_resolution"]["anchor_turn_id"])
        followup=restored.respond("它需要水吗？")
        self.assertEqual(followup["context_resolution"]["resolution_mode"],"CARRIED_FOCUS")
        self.assertEqual(followup["cognition"]["status"],"DIRECT")

    def test_topic_scoped_fact_ordinals_are_local_to_selected_topic(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("植物位于地球。")
        s.respond("猫属于动物。")
        selected=s.respond("回到植物")
        self.assertEqual(selected["topic_resolution"]["status"],"SELECTED")
        first=s.respond("主题内第1条事实是什么？")
        second=s.respond("主题内第2条事实是什么？")
        self.assertEqual(first["route"],"TOPIC_FACT_REFERENCE_LOOKUP")
        self.assertEqual(first["cognition"]["status"],"DIRECT_TOPIC_FACT_REFERENCE")
        self.assertEqual(first["cognition"]["topic_subject"],"植物")
        self.assertEqual(first["cognition"]["topic_ordinal"],1)
        self.assertEqual(second["cognition"]["topic_ordinal"],2)
        self.assertEqual({first["cognition"]["relation"],second["cognition"]["relation"]},
                         {"REQUIRES","位于"})
        self.assertEqual(s.context_focus["subject"],"植物")

    def test_explicit_topic_fact_selection_supports_follow_up_reference(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("植物位于地球。")
        s.respond("猫属于动物。")
        s.respond("回到植物")
        selected=s.respond("选择主题内第2条事实")
        self.assertEqual(selected["route"],"TOPIC_FACT_SELECTION")
        self.assertEqual(selected["cognition"]["status"],"TOPIC_FACT_SELECTED")
        self.assertEqual(s.context_focus["selected_fact_ref"]["object"],"地球")
        followup=s.respond("这条事实的原文是什么？")
        self.assertEqual(followup["route"],"TOPIC_SELECTED_FACT_LOOKUP")
        self.assertEqual(followup["cognition"]["status"],"DIRECT_SELECTED_TOPIC_FACT")
        self.assertEqual(followup["cognition"]["object"],"地球")
        self.assertIn("植物位于地球。",followup["reply"])
        self.assertEqual(s.context_focus["subject"],"植物")

    def test_correction_rebuilds_topic_focus_and_clears_selected_fact(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("回到植物")
        s.respond("选择主题内第1条事实")
        self.assertIsNotNone(s.context_focus.get("selected_fact_ref"))
        corrected=s.respond("不对，植物需要阳光。")
        self.assertEqual(len(s.cycle.memory.revisions),1)
        self.assertEqual(corrected["correction_resolution"]["status"],"UNIQUE")
        self.assertIsNone(s.context_focus.get("selected_fact_ref"))
        restored=DialogueSession.restore(s.snapshot())
        self.assertIsNone(restored.context_focus.get("selected_fact_ref"))

    def test_selected_topic_fact_reference_survives_snapshot_restore(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("植物位于地球。")
        s.respond("回到植物")
        s.respond("选择主题内第2条事实")
        restored=DialogueSession.restore(s.snapshot())
        self.assertEqual(restored.context_focus["selected_fact_ref"]["object"],"地球")
        result=restored.respond("这条事实是什么？")
        self.assertEqual(result["cognition"]["object"],"地球")

    def test_snapshot_rejects_forged_selected_topic_fact_reference(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("植物位于地球。")
        s.respond("回到植物")
        s.respond("选择主题内第2条事实")
        payload=s.snapshot()
        payload["context_focus"]["selected_fact_ref"]["object"]="火星"
        with self.assertRaisesRegex(ValueError,"active subject evidence"):
            DialogueSession.restore(payload)

    def test_snapshot_rejects_simultaneous_fact_and_object_selection(self):
        s=self.session()
        s.respond("植物需要地球。")
        s.respond("回到植物")
        s.respond("选择主题内对象地球")
        payload=s.snapshot()
        payload["context_focus"]["selected_fact_ref"]=dict(
            payload["context_focus"]["object_focus"]["fact_refs"][0])
        with self.assertRaisesRegex(ValueError,"active subject evidence"):
            DialogueSession.restore(payload)

    def test_snapshot_nested_mutation_does_not_mutate_live_session(self):
        s=self.session()
        s.respond("植物需要地球。")
        s.respond("回到植物")
        s.respond("选择主题内对象地球")
        payload=s.snapshot()
        payload["context_focus"]["object_focus"]["fact_refs"][0]["object"]="火星"
        self.assertEqual(s.context_focus["object_focus"]["fact_refs"][0]["object"],"地球")
        payload2=s.snapshot()
        payload2["turns"][0]["content"]="tampered"
        self.assertEqual(s.turns[0]["content"],"植物需要地球。")

    def test_restore_detaches_nested_context_from_input_payload(self):
        s=self.session()
        s.respond("植物需要地球。")
        s.respond("回到植物")
        s.respond("选择主题内对象地球")
        payload=s.snapshot()
        restored=DialogueSession.restore(payload)
        payload["context_focus"]["object_focus"]["fact_refs"][0]["object"]="火星"
        self.assertEqual(restored.context_focus["object_focus"]["fact_refs"][0]["object"],"地球")

    def test_snapshot_rejects_user_turn_content_diverging_from_raw_observation(self):
        s=self.session()
        s.respond("植物需要水。")
        payload=s.snapshot()
        payload["turns"][0]["content"]="植物需要阳光。"
        with self.assertRaisesRegex(ValueError,"does not match its immutable raw observation"):
            DialogueSession.restore(payload)

    def test_snapshot_rejects_turn_id_outside_session_sequence_namespace(self):
        s=self.session()
        s.respond("植物需要水。")
        payload=s.snapshot()
        payload["turns"][0]["turn_id"]="other-session:turn:1"
        payload["turns"][1]["reply_to"]="other-session:turn:1"
        payload["cognitive_record"]["observations"][0]["observation_id"]="other-session:turn:1"
        payload["cognitive_record"]["observations"][0]["content_sha256"]=__import__("hashlib").sha256(
            payload["cognitive_record"]["observations"][0]["content"].encode("utf-8")).hexdigest()
        with self.assertRaisesRegex(ValueError,"does not match its session and sequence"):
            DialogueSession.restore(payload)

    def test_topic_object_selection_and_fact_lookup_are_explicit(self):
        s=self.session()
        s.respond("植物需要地球。")
        s.respond("植物位于地球。")
        s.respond("猫属于动物。")
        s.respond("回到植物")
        selected=s.respond("选择主题内对象地球")
        self.assertEqual(selected["route"],"TOPIC_OBJECT_SELECTION")
        self.assertEqual(selected["cognition"]["status"],"TOPIC_OBJECT_SELECTED")
        self.assertEqual(selected["cognition"]["object"],"地球")
        result=s.respond("这个对象有哪些事实？")
        self.assertEqual(result["route"],"TOPIC_OBJECT_FACTS_LOOKUP")
        self.assertEqual(result["cognition"]["status"],"DIRECT_TOPIC_OBJECT_FACTS")
        self.assertEqual(result["cognition"]["object"],"地球")
        self.assertEqual(len(result["cognition"]["facts"]),2)
        self.assertEqual({item["relation"] for item in result["cognition"]["facts"]},
                         {"REQUIRES","位于"})

    def test_topic_object_selection_does_not_guess_unknown_object(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("回到植物")
        result=s.respond("选择主题内对象火星")
        self.assertEqual(result["cognition"]["status"],"TOPIC_OBJECT_NOT_FOUND")
        self.assertNotIn("object_focus",s.context_focus)

    def test_correction_rebuilds_topic_and_invalidates_old_object_selection(self):
        s=self.session()
        s.respond("植物位于地球。")
        s.respond("回到植物")
        s.respond("选择主题内对象地球")
        self.assertIsNotNone(s.context_focus.get("object_focus"))
        s.respond("不对，植物位于火星。")
        self.assertNotIn("object_focus",s.context_focus)
        restored=DialogueSession.restore(s.snapshot())
        self.assertNotIn("object_focus",restored.context_focus)

    def test_topic_object_focus_survives_snapshot_and_rejects_forgery(self):
        s=self.session()
        s.respond("植物位于地球。")
        s.respond("回到植物")
        s.respond("选择主题内对象地球")
        restored=DialogueSession.restore(s.snapshot())
        self.assertEqual(restored.context_focus["object_focus"]["object"],"地球")
        self.assertEqual(restored.respond("这个对象有哪些事实？")["cognition"]["facts"][0]["object"],"地球")
        payload=s.snapshot()
        payload["context_focus"]["object_focus"]["fact_refs"][0]["object"]="火星"
        with self.assertRaisesRegex(ValueError,"active subject evidence"):
            DialogueSession.restore(payload)

    def test_topic_scoped_fact_reference_requires_selected_topic(self):
        s=self.session()
        result=s.respond("主题内第1条事实是什么？")
        self.assertEqual(result["route"],"TOPIC_FACT_REFERENCE_LOOKUP")
        self.assertEqual(result["cognition"]["status"],"NEEDS_TOPIC_CONTEXT")
        self.assertIsNone(s.context_focus)

    def test_topic_scoped_fact_reference_does_not_fall_back_to_global_ordinal(self):
        s=self.session()
        s.respond("猫属于动物。")
        s.respond("植物需要水。")
        s.respond("回到植物")
        result=s.respond("主题内第2条事实是什么？")
        self.assertEqual(result["route"],"TOPIC_FACT_REFERENCE_LOOKUP")
        self.assertEqual(result["cognition"]["status"],"TOPIC_FACT_REFERENCE_NOT_FOUND")
        self.assertEqual(result["cognition"]["available_fact_count"],1)
        self.assertEqual(s.context_focus["subject"],"植物")

    def test_topic_recall_does_not_invent_unknown_subject(self):
        s=self.session()
        result=s.respond("回到独角兽")
        self.assertEqual(result["route"],"TOPIC_RECALL")
        self.assertEqual(result["cognition"]["status"],"TOPIC_NOT_AVAILABLE")
        self.assertEqual(result["topic_resolution"]["status"],"NOT_FOUND")
        self.assertIsNone(s.context_focus)

    def test_context_focus_survives_snapshot_restore(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("它需要水吗？")
        restored=DialogueSession.restore(s.snapshot())
        result=restored.respond("它需要水吗？")
        self.assertEqual(result["context_resolution"]["resolution_mode"],"CARRIED_FOCUS")
        self.assertEqual(result["cognition"]["status"],"DIRECT")

    def test_snapshot_rejects_focus_anchor_that_is_not_a_user_turn(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("它需要水吗？")
        payload=s.snapshot()
        payload["context_focus"]["anchor_turn_id"]="forged:turn:999"
        with self.assertRaisesRegex(ValueError,"active subject evidence"):
            DialogueSession.restore(payload)

    def test_stale_focus_is_cleared_when_anchor_evidence_is_no_longer_active(self):
        s=self.session()
        first=s.respond("植物需要水。")
        s.respond("它需要水吗？")
        s.respond("不对，植物需要阳光。")
        s.respond("今天天气不错。")
        s.context_focus={"subject":"植物","anchor_turn_id":first["user_turn_id"]}
        result=s.respond("它需要水吗？")
        self.assertEqual(result["context_resolution"]["status"],"NEEDS_CONTEXT")
        self.assertIsNone(s.context_focus)

    def test_explicit_correction_supersedes_active_fact_without_deleting_history(self):
        s=self.session()
        first=s.respond("猫位于植物。")
        corrected=s.respond("不对，猫位于动物。")
        self.assertEqual(first["knowledge_count"],1)
        self.assertEqual(corrected["knowledge_count"],1)
        self.assertEqual(corrected["cognition"]["revision_count"],1)
        self.assertEqual(len(s.cycle.memory.all_facts),2)
        self.assertEqual(len(s.cycle.memory.facts),1)
        revision=s.cycle.memory.revisions[0]
        self.assertEqual(revision.previous_source,first["user_turn_id"])
        self.assertEqual(revision.replacement_source,corrected["user_turn_id"])
        self.assertEqual(corrected["correction_resolution"]["status"],"UNIQUE")
        self.assertEqual(corrected["correction_resolution"]["target_source"],first["user_turn_id"])
        self.assertEqual(revision.reason,"EXPLICIT_USER_CORRECTION")
        self.assertEqual(revision.previous_evidence,"猫位于植物。")
        self.assertEqual(revision.replacement_evidence,"不对，猫位于动物。")
        events=s.cycle.events
        self.assertEqual([event["sequence"] for event in events],list(range(1,len(events)+1)))
        revision_event=next(event for event in events if event["type"]=="FACT_REVISED")
        self.assertEqual(revision_event["revision_sequence"],1)
        self.assertEqual(revision_event["sequence"],len(events))
        result=s.cycle.memory.query("猫","位于")
        self.assertEqual(result["status"],"ANSWER")
        self.assertEqual(result["answer"],"动物")

    def test_plain_contradiction_is_not_silently_treated_as_correction(self):
        s=self.session()
        s.respond("猫位于植物。")
        s.respond("猫位于动物。")
        result=s.cycle.memory.query("猫","位于")
        self.assertEqual(len(s.cycle.memory.revisions),0)
        self.assertEqual(result["status"],"CONFLICT")
        self.assertEqual(len(s.cycle.memory.all_facts),2)

    def test_correction_history_survives_snapshot_restore(self):
        s=self.session()
        s.respond("猫位于植物。")
        s.respond("更正：猫位于动物。")
        restored=DialogueSession.restore(s.snapshot())
        self.assertEqual(len(restored.cycle.memory.all_facts),2)
        self.assertEqual(len(restored.cycle.memory.revisions),1)
        self.assertEqual(len(restored.cycle.memory.facts),1)
        self.assertEqual(restored.cycle.memory.query("猫","位于")["answer"],"动物")

    def test_ambiguous_correction_does_not_supersede_multiple_candidates(self):
        s=self.session()
        s.respond("猫位于植物。")
        s.respond("猫位于生物。")
        s.respond("不对，猫位于动物。")
        self.assertEqual(len(s.cycle.memory.revisions),0)
        self.assertEqual(len(s.cycle.memory.facts),2)
        self.assertEqual(s.cycle.memory.query("猫","位于")["status"],"CONFLICT")


    def test_correction_does_not_supersede_sibling_fact_from_same_observation(self):
        s=self.session()
        s.respond("猫位于植物。猫需要水。")
        s.respond("不对，猫位于动物。")
        active={(f.subject,f.relation,f.object) for f in s.cycle.memory.facts}
        self.assertIn(("猫","REQUIRES","水"),active)
        self.assertIn(("猫","位于","动物"),active)
        self.assertNotIn(("猫","位于","植物"),active)
        self.assertEqual(len(s.cycle.memory.all_facts),3)


    def test_recognizes_explicit_cross_turn_correction_language(self):
        s=self.session()
        first=s.respond("猫位于植物。")
        corrected=s.respond("我刚才说错了，猫位于动物。")
        self.assertEqual(len(s.cycle.memory.revisions),1)
        revision=s.cycle.memory.revisions[0]
        self.assertEqual(revision.previous_source,first["user_turn_id"])
        self.assertEqual(revision.replacement_source,corrected["user_turn_id"])
        self.assertEqual(s.cycle.memory.query("猫","位于")["answer"],"动物")
        self.assertEqual(len(s.cycle.memory.all_facts),2)

    def test_cross_turn_correction_phrase_does_not_guess_between_prior_candidates(self):
        s=self.session()
        s.respond("猫位于植物。")
        s.respond("猫位于生物。")
        s.respond("前面那个结论不准确，猫位于动物。")
        self.assertEqual(len(s.cycle.memory.revisions),0)
        self.assertEqual(s.cycle.memory.query("猫","位于")["status"],"CONFLICT")

    def test_correction_chain_keeps_each_revision_link(self):
        s=self.session()
        s.respond("猫位于植物。")
        s.respond("不对，猫位于动物。")
        s.respond("我前面说错了，猫位于哺乳动物。")
        self.assertEqual(len(s.cycle.memory.revisions),2)
        self.assertEqual(len(s.cycle.memory.all_facts),3)
        self.assertEqual(len(s.cycle.memory.facts),1)
        self.assertEqual(s.cycle.memory.query("猫","位于")["answer"],"哺乳动物")
        self.assertEqual(s.cycle.memory.revisions[1].previous_source,
                         s.cycle.memory.revisions[0].replacement_source)
        self.assertEqual(s.cycle.memory.revisions[1].previous_evidence,
                         s.cycle.memory.revisions[0].replacement_evidence)


    def test_incomplete_correction_requests_replacement_without_mutating_facts(self):
        s=self.session()
        s.respond("猫属于植物。")
        before=len(s.cycle.memory.all_facts)
        result=s.respond("前面那个结论不准确。")
        self.assertIn("请告诉我正确的说法",result["reply"])
        self.assertEqual(len(s.cycle.memory.all_facts),before)
        self.assertEqual(len(s.cycle.memory.revisions),0)


    def test_targeted_location_correction_resolves_named_subject_and_keeps_raw_evidence(self):
        s=self.session()
        first=s.respond("猫位于植物。")
        corrected=s.respond("刚才猫的位置说错了，它应该位于动物")
        self.assertEqual(len(s.cycle.memory.revisions),1)
        revision=s.cycle.memory.revisions[0]
        self.assertEqual(revision.previous_source,first["user_turn_id"])
        self.assertEqual(revision.replacement_source,corrected["user_turn_id"])
        replacement=next(f for f in s.cycle.memory.all_facts if f.source==corrected["user_turn_id"])
        self.assertEqual(replacement.evidence,"刚才猫的位置说错了，它应该位于动物")
        self.assertEqual(s.record.observations[-1].content,"刚才猫的位置说错了，它应该位于动物")
        self.assertEqual(s.cycle.memory.query("猫","位于")["answer"],"动物")

    def test_historical_statement_reference_resolves_named_subject(self):
        s=self.session()
        first=s.respond("猫位于植物。")
        corrected=s.respond("前面关于猫的说法不对，它应该位于动物")
        self.assertEqual(corrected["correction_resolution"]["status"],"UNIQUE")
        self.assertEqual(corrected["correction_resolution"]["reference_kind"],"HISTORICAL_STATEMENT")
        self.assertEqual(corrected["correction_resolution"]["target_source"],first["user_turn_id"])
        self.assertEqual(corrected["correction_resolution"]["target_evidence"],"猫位于植物。")
        self.assertEqual(s.cycle.memory.query("猫","位于")["answer"],"动物")
        self.assertEqual(len(s.cycle.memory.revisions),1)

    def test_targeted_location_correction_does_not_match_another_subject(self):
        s=self.session()
        first=s.respond("猫位于植物。")
        dog=s.respond("狗位于水边。")
        result=s.respond("刚才猫的位置说错了，它应该位于动物")
        self.assertEqual(result["correction_resolution"]["status"],"UNIQUE")
        self.assertEqual(result["correction_resolution"]["target_source"],first["user_turn_id"])
        self.assertEqual(s.cycle.memory.query("猫","位于")["answer"],"动物")
        self.assertEqual(s.cycle.memory.query("狗","位于")["answer"],"水边")
        self.assertEqual(len(s.cycle.memory.revisions),1)

    def test_historical_statement_reference_abstains_when_multiple_sources_exist(self):
        s=self.session()
        s.respond("猫位于植物。")
        s.respond("猫位于生物。")
        result=s.respond("前面关于猫的说法不对，它应该位于动物")
        self.assertEqual(result["correction_resolution"]["status"],"AMBIGUOUS")
        self.assertEqual(result["correction_resolution"]["reference_kind"],"HISTORICAL_STATEMENT")
        self.assertEqual(len(result["correction_resolution"]["candidate_sources"]),2)
        self.assertEqual(len(s.cycle.memory.revisions),0)
        self.assertEqual(len(s.cycle.memory.facts),2)

    def test_targeted_location_correction_abstains_when_multiple_old_locations_exist(self):
        s=self.session()
        s.respond("猫位于植物。")
        s.respond("猫位于生物。")
        result=s.respond("刚才猫的位置说错了，它应该位于动物")
        self.assertEqual(len(s.cycle.memory.revisions),0)
        self.assertEqual(result["route"],"OBSERVATION")
        self.assertIn("多条位置记录",result["reply"])
        self.assertEqual(len(s.cycle.memory.facts),2)

    def test_targeted_location_correction_abstains_when_no_old_location_exists(self):
        s=self.session()
        result=s.respond("刚才猫的位置说错了，它应该位于动物")
        self.assertEqual(len(s.cycle.memory.revisions),0)
        self.assertEqual(result["route"],"OBSERVATION")
        self.assertIn("没有找到",result["reply"])
        self.assertEqual(len(s.cycle.memory.facts),0)
    def test_ordinal_reference_resolves_prior_observation_not_current_query(self):
        s=self.session()
        s.respond("植物需要水。")
        s.respond("今天讨论植物。")
        result=s.respond("第二条记录是什么？")
        resolution=result["reference_resolution"]
        self.assertEqual(resolution["status"],"UNIQUE")
        self.assertEqual(resolution["reference"]["kind"],"ORDINAL")
        self.assertEqual(resolution["candidates"][0]["observation_id"],s.turns[2]["turn_id"])
        self.assertNotEqual(resolution["candidates"][0]["observation_id"],result["user_turn_id"])
        self.assertEqual(result["route"],"REFERENCE_LOOKUP")
        self.assertEqual(result["cognition"]["status"],"DIRECT_REFERENCE")
        self.assertIn("今天讨论植物。",result["reply"])

    def test_immediate_prior_reference_uses_exact_previous_user_turn(self):
        s=self.session()
        s.respond("植物需要水。")
        result=s.respond("刚才那条记录是什么？")
        resolution=result["reference_resolution"]
        self.assertEqual(resolution["status"],"UNIQUE")
        self.assertEqual(resolution["reference"]["kind"],"ANCHORED")
        self.assertEqual(resolution["candidates"][0]["observation_id"],s.turns[0]["turn_id"])
        self.assertEqual(result["route"],"REFERENCE_LOOKUP")
        self.assertIn("植物需要水。",result["reply"])

    def test_missing_ordinal_reference_is_not_guessed(self):
        s=self.session()
        result=s.respond("第三条记录是什么？")
        self.assertEqual(result["reference_resolution"]["status"],"NOT_FOUND")
        self.assertEqual(result["reference_resolution"]["candidates"],[])
        self.assertEqual(result["route"],"REFERENCE_LOOKUP")
        self.assertEqual(result["cognition"]["status"],"REFERENCE_NOT_FOUND")


    def test_derived_answer_is_archived_and_survives_session_restore(self):
        session = self.session()
        session.respond("猫属于动物。")
        session.respond("动物需要水。")
        result = session.respond("猫需要水吗？")
        self.assertEqual(result["cognition"]["status"], "DERIVED")
        self.assertEqual(len(result["cognition"]["derivation_ids"]), 1)
        self.assertEqual(result["cognition"]["derivation_statuses"], ["ACTIVE"])
        self.assertEqual(len(session.derived_fact_archive.records), 1)
        self.assertFalse(any(
            fact.subject == "猫" and fact.relation == "REQUIRES"
            and fact.object == "水" for fact in session.cycle.memory.facts
        ))
        restored = DialogueSession.restore(session.snapshot())
        self.assertEqual(
            restored.derived_fact_archive.snapshot(),
            session.derived_fact_archive.snapshot()
        )

    def test_dialogue_query_graph_is_idempotent_and_reconciles_after_restore(self):
        session = self.session()
        session.respond("猫属于动物。")
        session.respond("动物需要水。")
        first = session.respond("猫需要水吗？")
        self.assertEqual(first["cognition"]["query_evidence"]["graph_admission"],
                         "ADMITTED")
        self.assertEqual(len(session.derivation_graph.nodes), 1)
        first_id = session.derivation_graph.nodes[0].derivation_id

        repeated = session.respond("猫需要水吗？")
        self.assertEqual(len(session.derivation_graph.nodes), 1)
        self.assertEqual(repeated["cognition"]["query_evidence"]["derivations"][0]
                         ["derivation_id"], first_id)

        restored = DialogueSession.restore(session.snapshot())
        after_restore = restored.respond("猫需要水吗？")
        self.assertEqual(len(restored.derivation_graph.nodes), 1)
        self.assertEqual(after_restore["cognition"]["query_evidence"]
                         ["graph_admission"], "ADMITTED")

        restored.respond("不对，动物需要食物。")
        stale_query = restored.respond("猫需要水吗？")
        self.assertEqual(stale_query["cognition"]["status"], "UNKNOWN")
        self.assertEqual(stale_query["cognition"]["query_evidence"]["path"],
                         "UNKNOWN")
        graph_statuses = {
            item["derivation_id"]: item["status"]
            for item in stale_query["derivation_graph_statuses"]
        }
        self.assertEqual(graph_statuses[first_id], "STALE")

    def test_direct_answer_does_not_create_derived_record(self):
        session = self.session()
        session.respond("猫需要水。")
        result = session.respond("猫需要水吗？")
        self.assertEqual(result["cognition"]["status"], "DIRECT")
        self.assertEqual(result["derived_fact_archive_statuses"], [])
        self.assertEqual(session.derived_fact_archive.records, [])

    def test_superseded_parent_marks_persisted_derivation_stale(self):
        session = self.session()
        session.respond("猫属于动物。")
        session.respond("动物需要水。")
        derived = session.respond("猫需要水吗？")
        self.assertEqual(derived["cognition"]["status"], "DERIVED")
        self.assertEqual(derived["derived_fact_archive_statuses"][0]["status"], "ACTIVE")
        corrected = session.respond("不对，动物需要食物。")
        self.assertEqual(corrected["cognition"]["revision_count"], 1)
        statuses = {item["derivation_id"]: item["status"]
                    for item in corrected["derived_fact_archive_statuses"]}
        derivation_id = derived["cognition"]["derivation_ids"][0]
        self.assertEqual(statuses[derivation_id], "STALE")
        follow_up = session.respond("猫需要水吗？")
        self.assertEqual(follow_up["cognition"]["status"], "UNKNOWN")
        self.assertEqual(
            {item["derivation_id"]: item["status"]
             for item in follow_up["derived_fact_archive_statuses"]}[derivation_id],
            "STALE"
        )
        self.assertEqual(
            {item["derivation_id"]: item["status"]
             for item in session.respond("今天的天气如何？")["derived_fact_archive_statuses"]}[derivation_id],
            "STALE"
        )


    def test_stale_derivation_projection_survives_dialogue_snapshot_restore(self):
        session = self.session()
        session.respond("猫属于动物。")
        session.respond("动物需要水。")
        derived = session.respond("猫需要水吗？")
        derivation_id = derived["cognition"]["derivation_ids"][0]
        session.respond("不对，动物需要食物。")
        restored = DialogueSession.restore(session.snapshot())
        statuses = {item["derivation_id"]: item["status"]
                    for item in restored.respond("猫需要水吗？")["derived_fact_archive_statuses"]}
        self.assertEqual(statuses[derivation_id], "STALE")
        self.assertEqual(restored.derived_fact_archive.records[0].status, "ACTIVE")
        self.assertEqual(restored.cycle.ask("猫需要水吗？")["status"], "UNKNOWN")


    def test_typed_derivation_graph_round_trips_with_dialogue_snapshot(self):
        from nca.derivation_graph import DerivationGraph

        session = self.session()
        session.respond("猫属于动物。")
        session.respond("动物属于生物。")
        facts = session.cycle.memory.facts
        cat_animal = next(f for f in facts if f.subject == "猫" and f.relation == "IS_A")
        animal_life = next(f for f in facts if f.subject == "动物" and f.relation == "IS_A")
        node = session.derivation_graph.add_validated(
            {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True},
            "IS_A_TRANSITIVITY", "1",
            [DerivationGraph.fact_ref(cat_animal), DerivationGraph.fact_ref(animal_life)],
            session.cycle.memory)
        snapshot = session.snapshot()
        self.assertIn("derivation_graph", snapshot)
        restored = DialogueSession.restore(snapshot)
        self.assertEqual(restored.derivation_graph.snapshot(), session.derivation_graph.snapshot())
        statuses = {item["derivation_id"]: item["status"]
                    for item in restored.respond("猫属于生物吗？")["derivation_graph_statuses"]}
        self.assertEqual(statuses[node.derivation_id], "ACTIVE")

    def test_dialogue_restore_reconciles_forged_graph_conclusion_as_invalidated(self):
        from nca.derivation_graph import DerivationGraph

        session = self.session()
        session.respond("猫属于动物。")
        session.respond("动物属于生物。")
        facts = session.cycle.memory.facts
        cat_animal = next(f for f in facts if f.subject == "猫" and f.relation == "IS_A")
        animal_life = next(f for f in facts if f.subject == "动物" and f.relation == "IS_A")
        session.derivation_graph.add_validated(
            {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True},
            "IS_A_TRANSITIVITY", "1",
            [DerivationGraph.fact_ref(cat_animal), DerivationGraph.fact_ref(animal_life)],
            session.cycle.memory)
        payload = session.snapshot()
        payload["derivation_graph"]["nodes"][0]["conclusion"]["object"] = "植物"
        restored = DialogueSession.restore(payload)
        response = restored.respond("猫属于生物吗？")
        statuses = response["derivation_graph_statuses"]
        self.assertEqual([item["status"] for item in statuses],
                         ["INVALIDATED", "ACTIVE"])
        self.assertEqual(response["cognition"]["query_evidence"]["path"], "DERIVED")
        self.assertEqual(
            response["cognition"]["query_evidence"]["graph_admission"], "ADMITTED")
        admitted = restored.derivation_graph.active_conclusions(restored.cycle.memory)
        self.assertEqual(len(admitted), 1)
        self.assertEqual(admitted[0]["conclusion"]["object"], "生物")
        self.assertNotEqual(admitted[0]["derivation_id"],
                            restored.derivation_graph.nodes[0].derivation_id)

    def test_dialogue_restore_rejects_cross_session_derivation_graph(self):
        session = self.session()
        payload = session.snapshot()
        payload["derivation_graph"]["session_id"] = "another-session"
        with self.assertRaisesRegex(ValueError, "belong to the dialogue session"):
            DialogueSession.restore(payload)

    def test_new_topic_supersedes_pending_clarification_without_hijacking_turn(self):
        session = self.session()
        session.respond("猫和狗都属于动物。")
        ambiguous = session.respond("它们属于动物吗？")
        self.assertEqual(ambiguous["cognition"]["status"], "NEEDS_CONTEXT")
        self.assertIsNotNone(session.pending_clarification)

        next_turn = session.respond("植物需要水。")
        self.assertEqual(next_turn["route"], "OBSERVATION")
        self.assertEqual(next_turn["cognition"]["clarification_lifecycle"]["status"],
                         "SUPERSEDED")
        self.assertEqual(
            next_turn["cognition"]["clarification_lifecycle"]["cue_turn_id"],
            ambiguous["user_turn_id"])
        self.assertIsNone(session.pending_clarification)
        restored = DialogueSession.restore(session.snapshot())
        self.assertIsNone(restored.pending_clarification)

    def test_explicit_clarification_still_resolves_pending_question(self):
        session = self.session()
        session.respond("猫和狗都属于动物。")
        session.respond("它们属于动物吗？")
        resolved = session.respond("我指猫")
        self.assertEqual(resolved["route"], "CLARIFICATION_RESOLVED")
        self.assertEqual(resolved["context_resolution"]["subject"], "猫")
        self.assertNotIn("clarification_lifecycle", resolved["cognition"])
        self.assertIsNone(session.pending_clarification)


    def test_clarification_lifecycle_is_persisted_and_bound_to_user_turns(self):
        session = self.session()
        session.respond("猫和狗都属于动物。")
        ambiguous = session.respond("它们属于动物吗？")
        opened = session.clarification_registry.episodes[-1]
        self.assertEqual(opened["status"], "OPEN")
        self.assertEqual(opened["cue_turn_id"], ambiguous["user_turn_id"])

        resolved = session.respond("我指猫")
        episode = session.clarification_registry.episodes[-1]
        self.assertEqual(resolved["route"], "CLARIFICATION_RESOLVED")
        self.assertEqual(episode["status"], "RESOLVED")
        self.assertEqual(episode["transition_turn_id"], resolved["user_turn_id"])
        self.assertEqual(len(session.clarification_registry.events), 2)
        # The context anchor must be the factual source turn, not the
        # non-factual "我指猫" clarification turn.
        self.assertEqual(
            session.context_focus["anchor_turn_id"],
            next(
                fact.source for fact in session.cycle.memory.facts
                if fact.subject == "猫"
            ),
        )
        self.assertNotEqual(
            session.context_focus["anchor_turn_id"], resolved["user_turn_id"]
        )

        restored = DialogueSession.restore(session.snapshot())
        self.assertEqual(restored.clarification_registry.snapshot(),
                         session.clarification_registry.snapshot())
        self.assertEqual(restored.clarification_registry.pending(), [])

    def test_superseded_clarification_lifecycle_survives_restore(self):
        session = self.session()
        session.respond("猫和狗都属于动物。")
        ambiguous = session.respond("它们属于动物吗？")
        superseding = session.respond("植物需要水。")
        episode = session.clarification_registry.episodes[-1]
        self.assertEqual(episode["status"], "SUPERSEDED")
        self.assertEqual(episode["cue_turn_id"], ambiguous["user_turn_id"])
        self.assertEqual(episode["transition_turn_id"], superseding["user_turn_id"])
        restored = DialogueSession.restore(session.snapshot())
        self.assertEqual(restored.clarification_registry.episodes[-1]["status"],
                         "SUPERSEDED")
        self.assertEqual(restored.clarification_registry.events[-1]["payload"]["transition_turn_id"],
                         superseding["user_turn_id"])

    def test_restore_rejects_clarification_cue_that_does_not_match_source_turn(self):
        session = self.session()
        session.respond("猫和狗都属于动物。")
        session.respond("它们属于动物吗？")
        payload = session.snapshot()
        payload["clarification_registry"]["episodes"][0]["original_question"] = "它属于动物吗？"
        with self.assertRaisesRegex(ValueError, "opening evidence diverges"):
            DialogueSession.restore(payload)

    def test_restore_rejects_clarification_transition_to_unknown_turn(self):
        session = self.session()
        session.respond("猫和狗都属于动物。")
        session.respond("它们属于动物吗？")
        session.respond("植物需要水。")
        payload = session.snapshot()
        payload["clarification_registry"]["episodes"][0]["transition_turn_id"] = "missing-turn"
        payload["clarification_registry"]["events"][1]["payload"]["transition_turn_id"] = "missing-turn"
        restored_registry = payload["clarification_registry"]
        # The registry's internal projection is consistent; the dialogue anchor is not.
        with self.assertRaisesRegex(ValueError, "later immutable user turn"):
            DialogueSession.restore(payload)

if __name__=="__main__": unittest.main()
