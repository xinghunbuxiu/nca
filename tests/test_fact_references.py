import unittest

from nca.facts import Fact, FactRevision
from nca.references import FactReference, FactReferenceResolver


class FactReferenceResolverTests(unittest.TestCase):
    def setUp(self):
        self.facts = (
            Fact("猫", "属于", "植物", True, "猫属于植物。", "turn-1"),
            Fact("猫", "需要", "水", True, "猫需要水。", "turn-1"),
            Fact("猫", "属于", "动物", True, "不对，猫属于动物。", "turn-2"),
        )
        self.revisions = (
            FactRevision(
                revision_id="revision:1", subject="猫", relation="属于",
                previous_source="turn-1", replacement_source="turn-2",
                previous_object="植物", replacement_object="动物",
                previous_polarity=True, replacement_polarity=True,
                reason="EXPLICIT_USER_CORRECTION", sequence=1,
                previous_evidence="猫属于植物。", replacement_evidence="不对，猫属于动物。",
            ),
        )
        self.resolver = FactReferenceResolver(self.facts, self.revisions)

    def test_ordinal_uses_append_only_archive_order(self):
        result = self.resolver.resolve(FactReference("ORDINAL", ordinal=2))
        self.assertEqual(result.status, "UNIQUE")
        item = result.candidates[0]
        self.assertEqual(item.sequence, 2)
        self.assertEqual((item.subject, item.relation, item.object), ("猫", "需要", "水"))
        self.assertEqual(item.status, "ACTIVE")

    def test_superseded_fact_retains_revision_trace(self):
        item = self.resolver.resolve(FactReference("ORDINAL", ordinal=1)).candidates[0]
        self.assertEqual(item.status, "SUPERSEDED")
        self.assertEqual(item.revision_ids, ("revision:1",))
        self.assertEqual(item.evidence, "猫属于植物。")

    def test_replacement_fact_is_active_and_links_same_revision(self):
        item = self.resolver.resolve(FactReference("ORDINAL", ordinal=3)).candidates[0]
        self.assertEqual(item.status, "ACTIVE")
        self.assertEqual(item.revision_ids, ("revision:1",))

    def test_missing_ordinal_does_not_substitute_another_fact(self):
        result = self.resolver.resolve(FactReference("ORDINAL", ordinal=4))
        self.assertEqual(result.status, "NOT_FOUND")
        self.assertEqual(result.candidates, ())

    def test_invalid_fact_reference_is_rejected(self):
        with self.assertRaises(ValueError):
            self.resolver.resolve(FactReference("ORDINAL", ordinal=0))


if __name__ == "__main__":
    unittest.main()
