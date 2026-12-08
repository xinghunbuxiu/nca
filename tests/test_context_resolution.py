import unittest
from nca.context_resolution import (
    EntityTypeEvidence, IdentityEvidence, RoleEvidence, resolve_nominal_copula,
)

class ContextResolutionTests(unittest.TestCase):
    def test_class_membership_requires_both_types(self):
        result = resolve_nominal_copula("猫", "动物", [
            EntityTypeEvidence("猫", "INSTANCE", "s"),
            EntityTypeEvidence("动物", "CLASS", "o"),
        ])
        self.assertEqual((result.status, result.relation), ("RESOLVED", "IS_A"))
        self.assertEqual(set(result.evidence), {"s", "o"})

    def test_identity_uses_explicit_alias_evidence(self):
        result = resolve_nominal_copula("晨星", "金星", identities=[
            IdentityEvidence("金星", "晨星", "alias")
        ])
        self.assertEqual((result.status, result.relation), ("RESOLVED", "IDENTITY"))

    def test_role_requires_exact_context_frame(self):
        result = resolve_nominal_copula("北京", "中国的首都", roles=[
            RoleEvidence("北京", "中国的首都", "中国", "CAPITAL_OF", "role")
        ])
        self.assertEqual((result.status, result.relation), ("RESOLVED", "CAPITAL_OF"))

    def test_missing_or_incomplete_context_abstains(self):
        result = resolve_nominal_copula("玫瑰", "植物", [
            EntityTypeEvidence("玫瑰", "INSTANCE", "only-subject")
        ])
        self.assertEqual(result.status, "NEEDS_CONTEXT")

    def test_conflicting_evidence_is_not_silently_chosen(self):
        result = resolve_nominal_copula("猫", "动物", [
            EntityTypeEvidence("猫", "INSTANCE", "type-s"),
            EntityTypeEvidence("动物", "CLASS", "type-o"),
        ], identities=[IdentityEvidence("猫", "动物", "alias")])
        self.assertEqual(result.status, "CONFLICT")
        self.assertIsNone(result.relation)

    def test_empty_arguments_rejected(self):
        with self.assertRaises(ValueError):
            resolve_nominal_copula("", "水果")

if __name__ == "__main__":
    unittest.main()
