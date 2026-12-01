import unittest
from nca.copula import assess_copula

class CopulaAssessmentTests(unittest.TestCase):
    def test_property_shape(self):
        self.assertEqual(assess_copula("苹果是红色的。").status, "PROPERTY_CANDIDATE")
        self.assertEqual(assess_copula("水是透明的。").status, "PROPERTY_CANDIDATE")
    def test_nominal_needs_context(self):
        self.assertEqual(assess_copula("苹果是水果。").status, "NOMINAL_NEEDS_CONTEXT")
        self.assertEqual(assess_copula("北京是中国的首都。").status, "NOMINAL_NEEDS_CONTEXT")
        self.assertEqual(assess_copula("晨星是金星。").status, "NOMINAL_NEEDS_CONTEXT")
    def test_negative_nominal(self):
        self.assertEqual(assess_copula("苹果不是蔬菜。").status, "NEGATED_NOMINAL_NEEDS_CONTEXT")
    def test_explicit_relation_precedence(self):
        self.assertEqual(assess_copula("法国的首都是巴黎。").status, "EXPLICIT_RELATION")
        self.assertEqual(assess_copula("上海位于中国。").status, "EXPLICIT_RELATION")
        self.assertEqual(assess_copula("猫属于动物。").status, "EXPLICIT_RELATION")
    def test_non_copula(self):
        self.assertEqual(assess_copula("今天下雨了。").status, "NOT_APPLICABLE")

if __name__ == "__main__":
    unittest.main()
