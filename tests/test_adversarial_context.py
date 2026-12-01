import unittest
from nca.context_resolution import EntityTypeEvidence, IdentityEvidence, RoleEvidence
from nca.adversarial_context import SourceStatus, resolve_with_policy
class AdversarialContextTests(unittest.TestCase):
    def p(self,*rows): return [SourceStatus(*x) for x in rows]
    def test_expired_identity_ignored(self):
        r=resolve_with_policy("晨星","金星",identities=[IdentityEvidence("晨星","金星","old")],source_status=self.p(("old",True,"2025-01-01")))
        self.assertEqual(r.status,"NEEDS_CONTEXT")
    def test_untrusted_and_unregistered_ignored(self):
        e=IdentityEvidence("甲","乙","fake")
        self.assertEqual(resolve_with_policy("甲","乙",identities=[e],source_status=self.p(("fake",False,None))).status,"NEEDS_CONTEXT")
        self.assertEqual(resolve_with_policy("甲","乙",identities=[e]).status,"NEEDS_CONTEXT")
    def test_overlapping_types_conflict(self):
        r=resolve_with_policy("苹果","水果",entity_types=[EntityTypeEvidence("苹果","INSTANCE","a"),EntityTypeEvidence("苹果","CLASS","b"),EntityTypeEvidence("水果","CLASS","c")],source_status=self.p(("a",True,None),("b",True,None),("c",True,None)))
        self.assertEqual(r.status,"CONFLICT")
    def test_near_name_does_not_match(self):
        r=resolve_with_policy("晨星（品牌）","金星",identities=[IdentityEvidence("晨星","金星","a")],source_status=self.p(("a",True,None)))
        self.assertEqual(r.status,"NEEDS_CONTEXT")
    def test_same_relation_different_objects_conflict(self):
        roles=[RoleEvidence("北京","首都","中国","CAPITAL_OF","a"),RoleEvidence("北京","首都","虚构国","CAPITAL_OF","b")]
        r=resolve_with_policy("北京","首都",roles=roles,source_status=self.p(("a",True,None),("b",True,None)))
        self.assertEqual(r.status,"CONFLICT")
    def test_different_relations_conflict(self):
        roles=[RoleEvidence("上海","中心","中国","FINANCIAL_CENTER_OF","a"),RoleEvidence("上海","中心","中国","CAPITAL_OF","b")]
        r=resolve_with_policy("上海","中心",roles=roles,source_status=self.p(("a",True,None),("b",True,None)))
        self.assertEqual(r.status,"CONFLICT")
    def test_trusted_fresh_resolves(self):
        r=resolve_with_policy("鲸鱼","哺乳动物",entity_types=[EntityTypeEvidence("鲸鱼","INSTANCE","s"),EntityTypeEvidence("哺乳动物","CLASS","p")],source_status=self.p(("s",True,"2027-01-01"),("p",True,None)))
        self.assertEqual((r.status,r.relation),("RESOLVED","IS_A")); self.assertEqual(set(r.evidence),{"s","p"})
    def test_fresh_identity_survives_expired_duplicate(self):
        r=resolve_with_policy("周树人","鲁迅",identities=[IdentityEvidence("周树人","鲁迅","old"),IdentityEvidence("周树人","鲁迅","now")],source_status=self.p(("old",True,"2024-01-01"),("now",True,None)))
        self.assertEqual((r.status,r.relation),("RESOLVED","IDENTITY")); self.assertEqual(r.evidence,("now",))
    def test_untrusted_type_not_conflicting(self):
        r=resolve_with_policy("猫","动物",entity_types=[EntityTypeEvidence("猫","INSTANCE","good"),EntityTypeEvidence("猫","CLASS","bad"),EntityTypeEvidence("动物","CLASS","c")],source_status=self.p(("good",True,None),("bad",False,None),("c",True,None)))
        self.assertEqual((r.status,r.relation),("RESOLVED","IS_A"))
    def test_duplicate_registry_rejected(self):
        with self.assertRaises(ValueError): resolve_with_policy("甲","乙",source_status=self.p(("x",True,None),("x",False,None)))
if __name__=="__main__": unittest.main()
