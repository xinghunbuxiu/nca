import unittest
from nca.intent import classify_intent
class IntentClassificationTests(unittest.TestCase):
    def test_question(self):
        self.assertEqual(classify_intent("猫为什么需要水？").status,"QUESTION")
        self.assertEqual(classify_intent("谁发明了电话？").status,"QUESTION")
    def test_reported(self):
        self.assertEqual(classify_intent("有人说巴黎位于法国。").status,"REPORTED")
        self.assertEqual(classify_intent("据报道南京位于中国。").status,"REPORTED")
    def test_conditional_uncertain(self):
        self.assertEqual(classify_intent("如果气温下降，水会结冰。").status,"CONDITIONAL")
        self.assertEqual(classify_intent("也许今天会下雨。").status,"UNCERTAIN")
    def test_bare_copula(self):
        self.assertEqual(classify_intent("苹果是水果。").status,"AMBIGUOUS")
        self.assertEqual(classify_intent("月亮是卫星。").status,"AMBIGUOUS")
    def test_explicit_relations(self):
        self.assertEqual(classify_intent("南京位于中国。").status,"DECLARATIVE")
        self.assertEqual(classify_intent("猫属于动物。").status,"DECLARATIVE")
        self.assertEqual(classify_intent("法国的首都是巴黎。").status,"DECLARATIVE")
if __name__=="__main__": unittest.main()
