import copy
import json
import unittest

from nca.article_context import analyze_article_contexts
from nca.article_learning import ArticleLearningSession
from nca.candidate_discovery import CandidateDiscoveryConfig
from nca.cognition import Observation
from nca.question_generation import (
    ResearchQuestionLedger,
    generate_research_questions,
)


class ResearchQuestionGenerationTests(unittest.TestCase):
    def setUp(self):
        self.session = ArticleLearningSession(CandidateDiscoveryConfig(
            min_length=2, max_length=2, min_occurrences=2,
            context_window=2, min_distinct_observations=2,
            min_distinct_sources=1, min_distinct_content_hashes=1,
            min_distinct_content_families=1,
        ))
        self.session.add_article(Observation.create(
            "fruit-article", "我吃苹果。苹果很甜。", "source-fruit"
        ))
        self.session.add_article(Observation.create(
            "company-article", "苹果公司。苹果手机。", "source-company"
        ))

    def generated(self):
        variations = analyze_article_contexts(self.session.analyze())
        return generate_research_questions(variations)

    def test_context_variation_generates_traceable_unanswered_question(self):
        questions = self.generated()
        question = next(item for item in questions if item.candidate_value == "苹果")
        self.assertEqual(question.question_kind, "CROSS_SOURCE_CONTEXT_REPLICATION")
        self.assertEqual(question.answer_status, "UNANSWERED")
        self.assertEqual(question.answer, "")
        self.assertEqual(question.evidence_status, "OBSERVATION_ONLY")
        self.assertEqual(set(question.source_ids), {"source-fruit", "source-company"})
        self.assertEqual(len(question.context_ids), 4)

    def test_question_generation_is_deterministic(self):
        self.assertEqual(self.generated(), self.generated())

    def test_question_ledger_is_append_only_and_retry_idempotent(self):
        question = next(
            item for item in self.generated() if item.candidate_value == "苹果"
        )
        ledger = ResearchQuestionLedger()
        self.assertTrue(ledger.add(question))
        snapshot = ledger.snapshot()
        self.assertFalse(ledger.add(question))
        self.assertEqual(snapshot, ledger.snapshot())
        with self.assertRaisesRegex(ValueError, "different content"):
            from dataclasses import replace
            ledger.add(replace(question, prompt="changed prompt"))

    def test_snapshot_restore_is_deterministic_and_json_compatible(self):
        ledger = ResearchQuestionLedger(self.generated())
        payload = ledger.snapshot()
        restored = ResearchQuestionLedger.restore(json.loads(json.dumps(payload)))
        self.assertEqual(restored.snapshot(), payload)

    def test_generated_question_cannot_be_marked_answered(self):
        question = next(
            item for item in self.generated() if item.candidate_value == "苹果"
        )
        from dataclasses import replace
        with self.assertRaisesRegex(ValueError, "remain unanswered"):
            ResearchQuestionLedger().add(
                replace(question, answer_status="ANSWERED", answer="fruit")
            )

    def test_single_context_does_not_generate_variation_question(self):
        session = ArticleLearningSession(self.session.config)
        session.add_article(Observation.create(
            "one-a", "重复片段。", "source-a"
        ))
        session.add_article(Observation.create(
            "one-b", "重复片段。", "source-b"
        ))
        variations = analyze_article_contexts(session.analyze())
        self.assertEqual(generate_research_questions(variations), ())


if __name__ == "__main__":
    unittest.main()
