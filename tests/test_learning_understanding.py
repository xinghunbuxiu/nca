import unittest

from nca.episode_memory import EpisodeEventType, EvidenceSource
from nca.learning_understanding import LearningUnderstandingSystem
from nca.facts import parse_sentence


class LearningUnderstandingRegressionTests(unittest.TestCase):
    def test_ordinary_ledger_events_do_not_advance_cognitive_time(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        self.assertEqual(system.cognitive_time.current_tick, 0)
        receipt = system.learning.learn("猫属于动物。", source_id="time-test")
        self.assertEqual(system.cognitive_time.current_tick, 0)
        encoding = next(
            event for event in system.ledger.events
            if event.event_type is EpisodeEventType.MEMORY_ENCODING
        )
        self.assertEqual(encoding.payload["encoding_tick"], 0)
        system.understanding.answer_question("猫属于动物吗？")
        self.assertEqual(system.cognitive_time.current_tick, 0)
        retrievals = [
            event for event in system.ledger.events
            if event.event_type is EpisodeEventType.MEMORY_RETRIEVAL
        ]
        self.assertTrue(retrievals)
        self.assertTrue(all(event.payload["tick"] == 0 for event in retrievals))
        self.assertTrue(system.validate_integrity()["valid"])

    def test_explicit_cognitive_time_advancement_is_replayable(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        system.learning.learn("猫属于动物。", source_id="time-test")
        system.cognitive_time.advance(7)
        self.assertEqual(system.cognitive_time.current_tick, 7)
        answer = system.understanding.answer_question("猫属于动物吗？")
        self.assertEqual(system.ledger.get(answer["retrieval_event_ids"][0]).payload["tick"], 7)
        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        self.assertEqual(restored.cognitive_time.current_tick, 7)
        self.assertTrue(restored.validate_integrity()["valid"])

    def test_cognitive_time_rejects_nonpositive_or_noninteger_steps(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        for invalid in (0, -1, True, 1.5):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    system.cognitive_time.advance(invalid)
        self.assertEqual(system.cognitive_time.current_tick, 0)

    def test_raw_input_is_preserved_even_when_parser_rejects_it(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        receipt = system.learning.learn("这句话暂时不符合解析模板。", source_id="note-1")
        raw = system.ledger.get(receipt.input_event_id)
        parsed = system.ledger.get(receipt.parse_event_id)
        self.assertEqual(raw.event_type, EpisodeEventType.INPUT)
        self.assertEqual(raw.payload["raw_content"], "这句话暂时不符合解析模板。")
        self.assertEqual(parsed.payload["parse_status"], "UNSUPPORTED")
        self.assertIsNone(receipt.knowledge_event_id)

    def test_learning_and_understanding_share_one_provenance_chain(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        first = system.learning.learn("猫属于动物。", source_id="lesson-1")
        second = system.learning.learn("动物需要水。", source_id="lesson-2")
        answer = system.understanding.answer_question("猫需要水吗？")

        self.assertEqual(answer["status"], "DERIVED")
        self.assertEqual(answer["epistemic_status"], "UNVERIFIED")
        self.assertEqual(len(answer["premise_input_event_ids"]), 2)
        self.assertEqual(len(answer["knowledge_event_ids"]), 2)
        result_event = system.ledger.get(answer["result_event_id"])
        self.assertEqual(result_event.event_type, EpisodeEventType.INFERENCE)
        self.assertIn(answer["query_event_id"], result_event.parent_event_ids)
        self.assertTrue(set(answer["knowledge_event_ids"]).issubset(result_event.parent_event_ids))
        self.assertTrue(set(answer["retrieval_event_ids"]).issubset(result_event.parent_event_ids))
        self.assertEqual(len(answer["retrieved_knowledge_event_ids"]), 2)
        self.assertEqual(len(answer["retrieval_event_ids"]), 2)
        for retrieval_event_id in answer["retrieval_event_ids"]:
            retrieval_event = system.ledger.get(retrieval_event_id)
            self.assertEqual(retrieval_event.event_type, EpisodeEventType.MEMORY_RETRIEVAL)
            self.assertTrue(retrieval_event.payload["cue_path"])
        for event_id in (first.input_event_id, second.input_event_id):
            self.assertIn(event_id, system.ledger._by_id)

    def test_repeated_same_source_does_not_create_independent_knowledge(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        first = system.learning.learn("猫属于动物。", source_id="same-document")
        repeated = system.learning.learn("猫属于动物。", source_id="same-document")
        self.assertNotEqual(first.input_event_id, repeated.input_event_id)
        self.assertEqual(first.origin_input_event_id, repeated.origin_input_event_id)
        self.assertFalse(repeated.added_to_knowledge)
        self.assertEqual(repeated.evidence_assessment_status, "INSUFFICIENT")
        self.assertEqual(len(system.knowledge.facts), 1)
        encoding_events = [
            event for event in system.ledger.events
            if event.event_type is EpisodeEventType.MEMORY_ENCODING
        ]
        self.assertEqual(len(encoding_events), 1)
        self.assertEqual(
            system.ledger.evidence_origin_ids(repeated.input_event_id),
            system.ledger.evidence_origin_ids(first.input_event_id),
        )

    def test_distinct_sources_remain_distinct_evidence_records(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        system.learning.learn("猫属于动物。", source_id="source-A")
        system.learning.learn("猫属于动物。", source_id="source-B")
        self.assertEqual(len(system.knowledge.facts), 2)
        assessment = system.learning.evidence_assessment_for(system.knowledge.facts[0])
        self.assertEqual(assessment.supporting_groups, 2)
        origins = {
            fact.source for fact in system.knowledge.facts
        }
        self.assertEqual(len(origins), 2)
        input_events = [
            event for event in system.ledger.events
            if event.event_type is EpisodeEventType.INPUT
        ]
        source_origin_ids = {
            event.payload["source_origin_event_id"] for event in input_events
        }
        self.assertEqual(len(source_origin_ids), 2)
        for source_origin_id in source_origin_ids:
            self.assertEqual(
                system.ledger.get(source_origin_id).event_type,
                EpisodeEventType.SOURCE_ORIGIN,
            )

    def test_single_source_is_recorded_but_not_treated_as_independent_confirmation(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        receipt = system.learning.learn("猫属于动物。", source_id="lesson-1")
        self.assertEqual(receipt.evidence_assessment_status, "INSUFFICIENT")
        assessment_event = system.ledger.get(receipt.evidence_assessment_event_id)
        self.assertEqual(assessment_event.event_type, EpisodeEventType.EVIDENCE_ASSESSMENT)
        self.assertEqual(assessment_event.payload["supporting_groups"], 1)

    def test_distinct_source_origins_can_support_but_do_not_verify_reality(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        system.learning.learn("猫属于动物。", source_id="lesson-1")
        receipt = system.learning.learn("猫属于动物。", source_id="lesson-2")
        self.assertEqual(receipt.evidence_assessment_status, "SUPPORTED")
        answer = system.understanding.answer_question("猫属于动物吗？")
        self.assertEqual(answer["evidence_assessment"]["status"], "SUPPORTED")
        self.assertEqual(answer["epistemic_status"], "UNVERIFIED")

    def test_different_statements_from_same_source_remain_dependent_and_conflicted(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        positive = parse_sentence("猫属于动物。")
        negative = parse_sentence("猫不属于动物。")
        self.assertEqual(positive.status, "PARSED", positive.reason)
        self.assertEqual(negative.status, "PARSED", negative.reason)
        self.assertEqual(positive.fact.relation, negative.fact.relation)
        system.learning.learn("猫属于动物。", source_id="same-book")
        receipt = system.learning.learn("猫不属于动物。", source_id="same-book")
        evidence_rows = system.learning._evidence_aggregator.evidence
        self.assertEqual(len(evidence_rows), 2)
        self.assertEqual(evidence_rows[0].claim_id, evidence_rows[1].claim_id)
        self.assertEqual(evidence_rows[0].origin_event_ids, evidence_rows[1].origin_event_ids)
        self.assertEqual(receipt.evidence_assessment_status, "CONFLICTED")
        first_input = next(
            event for event in system.ledger.events
            if event.event_type is EpisodeEventType.INPUT
            and event.payload["raw_content"] == "猫属于动物。"
        )
        second_input = system.ledger.get(receipt.input_event_id)
        self.assertEqual(
            first_input.payload["source_origin_event_id"],
            second_input.payload["source_origin_event_id"],
        )
        assessment = system.learning.evidence_assessment_for(
            system.knowledge.facts[0]
        )
        self.assertEqual(assessment.supporting_groups, 0)
        self.assertEqual(assessment.conflicting_groups, 1)
        self.assertEqual(len(assessment.groups), 1)
        answer = system.understanding.answer_question("猫属于动物吗？")
        self.assertEqual(answer["status"], "CONFLICT")
        self.assertEqual(answer["epistemic_status"], "CONFLICTED")

    def test_knowledge_revisions_preserve_history_and_mark_new_conflict(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        first = system.learning.learn("猫属于动物。", source_id="book-A")
        self.assertEqual(first.knowledge_revision_number, 1)
        self.assertEqual(first.knowledge_revision_status, "INSUFFICIENT")

        second = system.learning.learn("猫属于动物。", source_id="book-B")
        self.assertEqual(second.knowledge_revision_number, 2)
        self.assertEqual(second.knowledge_revision_status, "SUPPORTED")
        revision_two = system.ledger.get(second.knowledge_revision_event_id)
        self.assertEqual(
            revision_two.payload["previous_revision_event_id"],
            first.knowledge_revision_event_id,
        )
        self.assertIn(second.evidence_assessment_event_id, revision_two.parent_event_ids)
        expected_origins = tuple(sorted({
            system.ledger.origin_namespace + ":" +
            system.ledger.get(
                system.ledger.get(candidate_id).payload["origin_input_event_id"]
            ).payload["source_origin_event_id"]
            for candidate_id in revision_two.payload["candidate_event_ids"]
        }))
        self.assertEqual(system.ledger.evidence_origin_ids(revision_two.event_id), expected_origins)
        self.assertIn(first.knowledge_event_id, revision_two.payload["candidate_event_ids"])
        self.assertIn(second.knowledge_event_id, revision_two.payload["candidate_event_ids"])

        third = system.learning.learn("猫不属于动物。", source_id="book-C")
        self.assertEqual(third.knowledge_revision_number, 3)
        self.assertEqual(third.knowledge_revision_status, "CONFLICTED")
        revision_three = system.ledger.get(third.knowledge_revision_event_id)
        self.assertEqual(revision_three.payload["resolution"], "UNRESOLVED_CONFLICT")
        self.assertEqual(
            revision_three.payload["previous_revision_event_id"],
            second.knowledge_revision_event_id,
        )
        self.assertEqual(len(system.knowledge.facts), 3)
        self.assertEqual(
            system.ledger.get(first.knowledge_revision_event_id).payload["state_status"],
            "INSUFFICIENT",
        )
        self.assertEqual(
            system.ledger.get(second.knowledge_revision_event_id).payload["state_status"],
            "SUPPORTED",
        )
        self.assertIsNotNone(system.ledger.get(first.knowledge_event_id))

        answer = system.understanding.answer_question("猫属于动物吗？")
        self.assertEqual(answer["status"], "CONFLICT")
        self.assertEqual(answer["knowledge_revision"]["state_status"], "CONFLICTED")
        self.assertEqual(
            answer["knowledge_revision_event_id"],
            third.knowledge_revision_event_id,
        )
        result_event = system.ledger.get(answer["result_event_id"])
        self.assertIn(third.knowledge_revision_event_id, result_event.parent_event_ids)

        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        restored_revision = restored.learning.revision_for(system.knowledge.facts[0])
        self.assertEqual(restored_revision["revision_number"], 3)
        self.assertEqual(restored_revision["state_status"], "CONFLICTED")
        self.assertEqual(
            restored.learning.revision_event_for(system.knowledge.facts[0]),
            third.knowledge_revision_event_id,
        )

    def test_integrity_audit_covers_full_learning_retrieval_and_revision_chain(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        system.learning.learn("猫属于动物。", source_id="book-A")
        system.learning.learn("动物需要水。", source_id="book-B")
        answer = system.understanding.answer_question("猫需要水吗？")
        self.assertEqual(answer["status"], "DERIVED")

        report = system.validate_integrity()
        self.assertTrue(report["valid"])
        self.assertEqual(report["source_origin_count"], 2)
        self.assertEqual(report["input_count"], 2)
        self.assertEqual(report["knowledge_candidate_count"], 2)
        self.assertEqual(report["memory_encoding_count"], 2)
        self.assertEqual(report["memory_retrieval_count"], 2)
        self.assertEqual(report["knowledge_revision_count"], 2)

        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        restored_report = restored.validate_integrity()
        self.assertEqual(restored_report, report)

    def test_integrity_audit_rejects_broken_understanding_query_reference(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        system.ledger.append(
            event_id="broken-understanding",
            event_type=EpisodeEventType.INTERPRETATION,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={
                "answer": {"status": "UNKNOWN"},
                "query_event_id": "missing-query",
            },
        )
        with self.assertRaises(ValueError):
            system.validate_integrity()
        with self.assertRaises(ValueError):
            LearningUnderstandingSystem.from_json(
                system.to_json(), individual_id="person-A"
            )

    def test_unknown_answer_is_not_promoted_to_inference(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        answer = system.understanding.answer_question("火星需要水吗？")
        self.assertEqual(answer["status"], "UNKNOWN")
        self.assertEqual(answer["epistemic_status"], "UNKNOWN")
        result_event = system.ledger.get(answer["result_event_id"])
        self.assertEqual(result_event.event_type, EpisodeEventType.INTERPRETATION)
        self.assertEqual(answer["knowledge_event_ids"], [])

    def test_serialization_restore_rebuilds_shared_knowledge_and_indexes(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        receipt = system.learning.learn("猫属于动物。", source_id="lesson-1")
        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        answer = restored.understanding.answer_question("猫属于动物吗？")
        self.assertEqual(answer["status"], "DIRECT")
        self.assertEqual(answer["epistemic_status"], "UNVERIFIED")
        self.assertEqual(answer["premise_input_event_ids"], [receipt.origin_input_event_id])
        self.assertEqual(answer["evidence_assessment"]["status"], "INSUFFICIENT")
        self.assertEqual(
            answer["evidence_assessment_event_id"],
            receipt.evidence_assessment_event_id,
        )
        self.assertEqual(len(answer["retrieval_event_ids"]), 1)
        trace = next(
            item for item in restored.learning.memory_accessibility.traces
            if item.event_id == receipt.knowledge_event_id
        )
        self.assertEqual(trace.retrieval_count, 1)
        restored_again = LearningUnderstandingSystem.from_json(
            restored.to_json(), individual_id="person-A"
        )
        restored_trace = next(
            item for item in restored_again.learning.memory_accessibility.traces
            if item.event_id == receipt.knowledge_event_id
        )
        self.assertEqual(restored_trace.retrieval_count, 1)
        self.assertEqual(restored_trace.last_retrieval_tick, trace.last_retrieval_tick)
        repeated = restored_again.learning.learn("猫属于动物。", source_id="lesson-1")
        self.assertEqual(repeated.origin_input_event_id, receipt.origin_input_event_id)
        self.assertFalse(repeated.added_to_knowledge)
        self.assertEqual(
            system.ledger.get(receipt.input_event_id).payload["source_origin_event_id"],
            restored_again.ledger.get(repeated.input_event_id).payload["source_origin_event_id"],
        )

    def test_individual_memory_rejects_cross_individual_access(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        with self.assertRaises(ValueError):
            system.learning.learn("猫属于动物。", source_id="lesson-1", individual_id="person-B")
        with self.assertRaises(ValueError):
            system.understanding.answer_question(
                "猫属于动物吗？", individual_id="person-B"
            )

    def test_received_communication_is_rejected_until_origin_transfer_exists(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        with self.assertRaises(ValueError):
            system.learning.learn(
                "猫属于动物。",
                source=EvidenceSource.RECEIVED_COMMUNICATION,
                source_id="message-1",
            )

    def test_external_material_is_marked_as_external_input(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        receipt = system.learning.learn(
            "猫属于动物。",
            source=EvidenceSource.EXTERNAL_MATERIAL,
            source_id="public-text-1",
        )
        event = system.ledger.get(receipt.input_event_id)
        self.assertEqual(event.source, EvidenceSource.EXTERNAL_MATERIAL)


    def test_recall_changes_accessibility_without_changing_evidence_or_knowledge_revision(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        first = system.learning.learn("猫属于动物。", source_id="book-A")
        system.learning.learn("猫属于动物。", source_id="book-B")
        answer = system.understanding.answer_question("猫属于动物吗？")
        self.assertEqual(answer["status"], "DIRECT")

        fact = system.knowledge.facts[0]
        assessment_before = system.learning.evidence_assessment_for(fact)
        revision_before = system.learning.revision_event_for(fact)
        origins_before = system.ledger.evidence_origin_ids(first.knowledge_event_id)
        trace_before = next(
            item for item in system.learning.memory_accessibility.traces
            if item.event_id == first.knowledge_event_id
        )
        self.assertEqual(assessment_before.supporting_groups, 2)
        self.assertEqual(trace_before.retrieval_count, 1)

        system.cognitive_time.advance(5)
        recall_tick = system.cognitive_time.current_tick
        accessibility_before_recall = system.learning.memory_accessibility.accessibility(
            first.knowledge_event_id, tick=recall_tick
        )
        encoding_count_before_recall = len([
            event for event in system.ledger.events
            if event.event_type is EpisodeEventType.MEMORY_ENCODING
        ])
        system.learning.memory_accessibility.recall(
            first.knowledge_event_id,
            tick=recall_tick,
            cue_signature=("猫",),
        )

        trace_after = next(
            item for item in system.learning.memory_accessibility.traces
            if item.event_id == first.knowledge_event_id
        )
        self.assertEqual(trace_after.retrieval_count, 2)
        self.assertGreater(
            system.learning.memory_accessibility.accessibility(
                first.knowledge_event_id, tick=recall_tick
            ),
            accessibility_before_recall,
        )
        self.assertEqual(system.learning.evidence_assessment_for(fact), assessment_before)
        self.assertEqual(system.learning.revision_event_for(fact), revision_before)
        self.assertEqual(
            system.ledger.evidence_origin_ids(first.knowledge_event_id), origins_before
        )
        self.assertEqual(encoding_count_before_recall, 2)
        self.assertEqual(
            len([
                event for event in system.ledger.events
                if event.event_type is EpisodeEventType.MEMORY_ENCODING
            ]),
            encoding_count_before_recall,
        )
        self.assertTrue(system.validate_integrity()["valid"])

        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        restored_trace = next(
            item for item in restored.learning.memory_accessibility.traces
            if item.event_id == first.knowledge_event_id
        )
        self.assertEqual(restored_trace.retrieval_count, 2)
        self.assertEqual(
            restored.learning.evidence_assessment_for(restored.knowledge.facts[0]),
            assessment_before,
        )
        self.assertEqual(restored.learning.revision_event_for(restored.knowledge.facts[0]), revision_before)


if __name__ == "__main__":
    unittest.main()
