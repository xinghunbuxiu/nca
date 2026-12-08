import tempfile
import unittest
from pathlib import Path
from nca.facts import FactMemory, parse_sentence

class ChineseFactParsingTests(unittest.TestCase):
    def test_extracts_fact_and_source(self):
        result = parse_sentence("北京是中国的首都。", source="sample.txt")
        self.assertEqual(result.status, "PARSED")
        self.assertEqual(result.fact.subject, "北京")
        self.assertEqual(result.fact.relation, "是")
        self.assertEqual(result.fact.object, "中国的首都")
        self.assertEqual(result.fact.source, "sample.txt")
        self.assertEqual(result.fact.evidence, "北京是中国的首都。")

    def test_negative_copula_is_not_misparsed_as_positive(self):
        result = parse_sentence("巴黎不是德国。")
        self.assertEqual(result.status, "PARSED")
        self.assertEqual(result.fact.subject, "巴黎")
        self.assertFalse(result.fact.polarity)
        self.assertEqual(result.fact.object, "德国")

    def test_same_fact_from_distinct_sources_keeps_both_evidence_records(self):
        memory = FactMemory()
        memory.ingest("巴黎位于法国。", source="source-a")
        memory.ingest("巴黎位于法国。", source="source-b")
        self.assertEqual(len(memory.facts), 2)
        answer = memory.answer_question("巴黎位于哪里？")
        self.assertEqual(len(answer["evidence"]), 2)

    def test_uncertain_claim_is_not_ingested(self):
        result = parse_sentence("北京可能是中国的首都。")
        self.assertEqual(result.status, "UNSUPPORTED")
        self.assertIsNone(result.fact)

    def test_unsupported_sentence_is_not_guessed(self):
        self.assertEqual(parse_sentence("今天的天气很好。").status, "UNSUPPORTED")

    def test_answers_with_evidence(self):
        memory = FactMemory()
        memory.ingest("巴黎位于法国。", source="geography.txt")
        answer = memory.answer_question("巴黎位于哪里？")
        self.assertEqual(answer["status"], "ANSWER")
        self.assertEqual(answer["answer"], "法国")
        self.assertEqual(answer["evidence"][0]["source"], "geography.txt")

    def test_unknown_when_absent(self):
        answer = FactMemory().answer_question("火星位于哪里？")
        self.assertEqual(answer["status"], "UNKNOWN")
        self.assertIsNone(answer["answer"])

    def test_conflict_is_not_overwritten(self):
        memory = FactMemory()
        memory.ingest("巴黎位于法国。", source="a")
        memory.ingest("巴黎位于德国。", source="b")
        answer = memory.answer_question("巴黎位于哪里？")
        self.assertEqual(answer["status"], "CONFLICT")
        self.assertEqual(len(answer["evidence"]), 2)

    def test_duplicate_fact_is_deduplicated(self):
        memory = FactMemory()
        memory.ingest("巴黎位于法国。", source="same")
        memory.ingest("巴黎位于法国。", source="same")
        self.assertEqual(len(memory.facts), 1)

    def test_save_restore(self):
        memory = FactMemory()
        memory.ingest("爱因斯坦出生于德国。", source="history.txt")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "facts.json"
            memory.save(path)
            restored = FactMemory.load(path)
        self.assertEqual(restored.facts, memory.facts)

    def test_unsupported_question_does_not_guess(self):
        memory = FactMemory()
        memory.ingest("巴黎位于法国。")
        self.assertEqual(memory.answer_question("为什么巴黎位于法国？")["status"], "UNKNOWN")

if __name__ == "__main__":
    unittest.main()
