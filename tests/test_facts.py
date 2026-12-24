import tempfile
import unittest
from pathlib import Path
from nca.facts import Fact, FactMemory, FactRevision, classify_revision_intent, parse_sentence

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


    def test_coordinated_membership_expands_to_atomic_facts(self):
        memory = FactMemory()
        results = memory.ingest("a、o、e 都是普通话的单韵母。", source="lesson")
        self.assertEqual(len(results), 3)
        self.assertEqual({fact.subject for fact in memory.facts}, {"a", "o", "e"})
        self.assertTrue(all(fact.relation == "IS_A" for fact in memory.facts))
        self.assertTrue(all(fact.object == "普通话的单韵母" for fact in memory.facts))
        self.assertTrue(all(fact.evidence == "a、o、e 都是普通话的单韵母" for fact in memory.facts))

    def test_comma_separated_clauses_do_not_create_a_false_negative_fact(self):
        memory = FactMemory()
        results = memory.ingest("它们是汉语拼音中的字母写法，不是汉字。", source="lesson")
        self.assertFalse(any(fact.polarity is False for fact in memory.facts))
        self.assertTrue(all(result.fact is None or result.fact.subject != "它们是汉语拼音中的字母写法"
                            for result in results))

    def test_subjectless_negative_clause_is_not_misread_as_positive(self):
        result = parse_sentence("不是汉字。")
        self.assertEqual(result.status, "UNSUPPORTED")
        self.assertIsNone(result.fact)

    def test_unresolved_anaphoric_subject_is_not_promoted_to_a_fact(self):
        result = parse_sentence("它们是汉语拼音中的字母写法。")
        self.assertEqual(result.status, "AMBIGUOUS")
        self.assertIsNone(result.fact)

    def test_revision_intent_separates_correction_supplement_negation_and_conflict(self):
        prior = Fact("猫", "位于", "植物", True, "猫位于植物。", "turn:1")
        self.assertEqual(classify_revision_intent("不对，猫位于动物。", [prior]), "EXPLICIT_CORRECTION")
        self.assertEqual(classify_revision_intent("另外，猫需要水。", [prior]), "SUPPLEMENT")
        self.assertEqual(classify_revision_intent("不是猫位于植物而是猫位于动物。", [prior]), "NEGATION_CONTRAST")
        self.assertEqual(classify_revision_intent("猫位于动物。", [prior]), "CONTRADICTION")
        self.assertEqual(classify_revision_intent("猫需要水。", [prior]), "INDEPENDENT_ASSERTION")

    def test_revision_requires_exact_evidence_when_evidence_link_is_present(self):
        old = Fact("猫", "位于", "植物", True, "猫位于植物。", "turn:1")
        replacement = Fact("猫", "位于", "动物", True, "不对，猫位于动物。", "turn:2")
        memory = FactMemory([old, replacement])
        revision = FactRevision(
            revision_id="revision:1", subject="猫", relation="位于",
            previous_source="turn:1", replacement_source="turn:2",
            previous_object="植物", replacement_object="动物",
            previous_polarity=True, replacement_polarity=True,
            reason="EXPLICIT_USER_CORRECTION", sequence=1,
            previous_evidence="另一条并不存在的证据", replacement_evidence="不对，猫位于动物。")
        with self.assertRaisesRegex(ValueError, "archived previous and replacement facts"):
            memory.add_revision(revision)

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
