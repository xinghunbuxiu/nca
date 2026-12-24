import unittest
from nca.facts import Fact, FactMemory
from nca.derivation_graph import DerivationGraph
from nca.typed_derivation_rules import TYPED_RULE_REGISTRY

class TypedDerivationRuleTests(unittest.TestCase):
    def setUp(self):
        self.a=Fact("猫","IS_A","动物",True,"猫属于动物。","s1")
        self.b=Fact("动物","IS_A","生物",True,"动物属于生物。","s2")
        self.c=Fact("生物","REQUIRES","水",True,"生物需要水。","s3")
        self.memory=FactMemory([self.a,self.b,self.c])
        self.graph=DerivationGraph("typed-rules")
    def test_two_level_semantic_chain(self):
        first=self.graph.add_validated(
            {"subject":"猫","relation":"IS_A","object":"生物","polarity":True},
            "IS_A_TRANSITIVITY","1",
            [self.graph.fact_ref(self.a),self.graph.fact_ref(self.b)],self.memory)
        second=self.graph.add_validated(
            {"subject":"猫","relation":"REQUIRES","object":"水","polarity":True},
            "IS_A_INHERITS_REQUIRES","1",
            [self.graph.derivation_ref(self.graph.session_id,first.derivation_id),
             self.graph.fact_ref(self.c)],self.memory)
        self.assertEqual(second.sequence,2)
        premises=self.graph.resolved_premises(second.parent_refs,self.memory)
        self.assertEqual([p.kind for p in premises],["DERIVATION","FACT"])
        self.assertTrue(TYPED_RULE_REGISTRY.validate(
            second.rule_id,second.rule_version,second.conclusion,premises))
        self.assertFalse(any(f.subject=="猫" and f.relation=="REQUIRES"
                             for f in self.memory.all_facts))
    def test_disconnected_premises_rejected(self):
        wrong=Fact("植物","IS_A","生物",True,"植物属于生物。","s4")
        mem=FactMemory([self.a,wrong])
        with self.assertRaisesRegex(ValueError,"do not prove"):
            self.graph.add_validated(
                {"subject":"猫","relation":"IS_A","object":"生物","polarity":True},
                "IS_A_TRANSITIVITY","1",
                [self.graph.fact_ref(self.a),self.graph.fact_ref(wrong)],mem)
    def test_unknown_rule_version_rejected(self):
        with self.assertRaisesRegex(ValueError,"do not prove"):
            self.graph.add_validated(
                {"subject":"猫","relation":"IS_A","object":"生物","polarity":True},
                "IS_A_TRANSITIVITY","99",
                [self.graph.fact_ref(self.a),self.graph.fact_ref(self.b)],self.memory)
    def test_rejects_non_typed_premise(self):
        self.assertFalse(TYPED_RULE_REGISTRY.validate(
            "IS_A_TRANSITIVITY","1",
            {"subject":"猫","relation":"IS_A","object":"生物","polarity":True},
            [self.a]))
if __name__=="__main__": unittest.main()
