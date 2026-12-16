"""Prototype 116: query-triggered rehearsal must not become new evidence."""
import unittest
from experiments.query_rehearsal_evidence_boundary_116 import run_experiment
from nca.episode_memory import EpisodeEventType
from nca.learning_understanding import LearningUnderstandingSystem

class QueryRehearsalEvidenceBoundary116Tests(unittest.TestCase):
    def setUp(self):
        self.system = LearningUnderstandingSystem(individual_id="person-116")
        self.system.learning.learn("猫属于动物。", source_id="book-A")
        self.system.learning.learn("猫属于动物。", source_id="book-B")
        self.fact = self.system.knowledge.facts[0]

    def _events(self, event_type):
        return [event for event in self.system.ledger.events if event.event_type is event_type]

    def test_repeated_understanding_queries_rehearse_existing_candidates(self):
        candidates = {e.event_id for e in self._events(EpisodeEventType.KNOWLEDGE_CANDIDATE)}
        before = {t.event_id: t.retrieval_count for t in self.system.learning.memory_accessibility.traces}
        for _ in range(3):
            answer = self.system.understanding.answer_question("猫属于动物吗？")
            self.assertEqual(set(answer["retrieved_knowledge_event_ids"]), candidates)
        after = {t.event_id: t.retrieval_count for t in self.system.learning.memory_accessibility.traces}
        self.assertEqual(set(before), candidates)
        self.assertEqual(set(after), candidates)
        self.assertEqual({key: after[key] - before[key] for key in candidates},
                         {key: 3 for key in candidates})
        self.assertEqual(len(self._events(EpisodeEventType.MEMORY_RETRIEVAL)), 6)

    def test_query_rehearsal_does_not_create_new_evidence_or_revision(self):
        kinds = (EpisodeEventType.SOURCE_ORIGIN, EpisodeEventType.INPUT,
                 EpisodeEventType.KNOWLEDGE_CANDIDATE, EpisodeEventType.EVIDENCE_ASSESSMENT,
                 EpisodeEventType.KNOWLEDGE_REVISION)
        before_counts = {kind: len(self._events(kind)) for kind in kinds}
        before_assessment = self.system.learning.evidence_assessment_for(self.fact)
        before_revision = self.system.learning.revision_for(self.fact)
        for _ in range(4):
            self.system.understanding.answer_question("猫属于动物吗？")
        after_assessment = self.system.learning.evidence_assessment_for(self.fact)
        self.assertEqual({kind: len(self._events(kind)) for kind in kinds}, before_counts)
        self.assertEqual(after_assessment, before_assessment)
        self.assertEqual(self.system.learning.revision_for(self.fact), before_revision)
        self.assertEqual(after_assessment.status.value, "SUPPORTED")
        self.assertEqual(len(after_assessment.groups), 2)

    def test_retrieval_events_are_traceable_but_not_external_evidence_roots(self):
        candidates = {e.event_id for e in self._events(EpisodeEventType.KNOWLEDGE_CANDIDATE)}
        self.system.understanding.answer_question("猫属于动物吗？")
        retrievals = self._events(EpisodeEventType.MEMORY_RETRIEVAL)
        self.assertTrue(retrievals)
        for event in retrievals:
            self.assertTrue(set(event.parent_event_ids).issubset(candidates))
            self.assertEqual(event.source.value, "INTERNAL_INFERENCE")
            self.assertNotIn("evidence_origin_event_ids", event.payload)
            self.assertNotIn("external_evidence_origin_event_ids", event.payload)
        self.assertEqual(len(self._events(EpisodeEventType.SOURCE_ORIGIN)), 2)
        self.assertTrue(self.system.validate_integrity()["valid"])

    def test_query_repetition_preserves_meaning_but_changes_retrieval_history(self):
        first = self.system.understanding.answer_question("猫属于动物吗？")
        second = self.system.understanding.answer_question("猫属于动物吗？")
        for key in ("status", "answer", "subject", "relation", "object", "polarity", "proofs",
                    "epistemic_status", "evidence_assessment", "retrieved_knowledge_event_ids",
                    "knowledge_event_ids", "premise_input_event_ids"):
            self.assertEqual(first.get(key), second.get(key), key)
        self.assertNotEqual(first["query_event_id"], second["query_event_id"])
        self.assertNotEqual(first["retrieval_event_ids"], second["retrieval_event_ids"])
        self.assertTrue(self.system.validate_integrity()["valid"])

    def test_experiment_reports_rehearsal_and_evidence_as_separate_dimensions(self):
        result = run_experiment()
        self.assertTrue(result["query_semantics_stable"])
        self.assertTrue(result["source_origin_ids_unchanged"])
        self.assertTrue(result["input_ids_unchanged"])
        self.assertTrue(result["knowledge_candidate_ids_unchanged"])
        self.assertEqual(result["evidence_status_before"], "SUPPORTED")
        self.assertEqual(result["evidence_status_after"], "SUPPORTED")
        self.assertEqual(result["evidence_groups_before"], result["evidence_groups_after"])
        self.assertTrue(result["knowledge_revision_unchanged"])
        self.assertEqual(result["retrieval_event_count"], 6)
        self.assertTrue(result["retrieval_events_have_no_declared_external_origins"])
        self.assertTrue(result["integrity_valid"])

if __name__ == "__main__":
    unittest.main()
