import unittest

from nca.facts import Fact, FactMemory, FactRevision
from nca.derived_facts import (DerivedFactArchive, RuleDefinition, RuleRegistry,
                               RULE_REGISTRY)


def f(subject, relation, obj, source):
    return Fact(subject, relation, obj, True, f"{subject}{relation}{obj}", source)


class DerivedFactArchiveTests(unittest.TestCase):
    def setUp(self):
        self.a = f("猫", "IS_A", "动物", "s1")
        self.b = f("动物", "REQUIRES", "水", "s2")
        self.memory = FactMemory([self.a, self.b])
        self.archive = DerivedFactArchive("session-x")
        self.conclusion = {"subject": "猫", "relation": "REQUIRES",
                           "object": "水", "polarity": True}

    def test_persists_exact_parent_lineage_and_restores(self):
        self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                         [self.a, self.b], self.memory)
        restored = DerivedFactArchive.restore(self.archive.snapshot(), self.memory)
        self.assertEqual(restored.snapshot(), self.archive.snapshot())

    def test_repeated_identical_derivation_is_idempotent(self):
        first = self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                                 [self.a, self.b], self.memory)
        second = self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                                  [self.a, self.b], self.memory)
        self.assertEqual(first.derivation_id, second.derivation_id)
        self.assertEqual(len(self.archive.records), 1)

    def test_rejects_parent_missing_from_archive(self):
        with self.assertRaisesRegex(ValueError, "exist in the fact archive"):
            self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                             [self.a, f("动物", "REQUIRES", "水", "missing")],
                             self.memory)

    def test_rejects_forged_parent_during_restore(self):
        self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                         [self.a, self.b], self.memory)
        payload = self.archive.snapshot()
        payload["records"][0]["parent_fact_refs"][0]["source"] = "forged"
        with self.assertRaisesRegex(ValueError, "missing or forged"):
            DerivedFactArchive.restore(payload, self.memory)

    def test_rejects_duplicate_parent_refs(self):
        with self.assertRaisesRegex(ValueError, "unique parent"):
            self.archive.add(self.conclusion, "IS_A_TRANSITIVITY", "1",
                             [self.a, self.a], self.memory)

    def test_rejects_rule_version_mismatch(self):
        with self.assertRaisesRegex(ValueError, "rule version"):
            self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "2",
                             [self.a, self.b], self.memory)

    def test_rejects_parents_that_do_not_prove_conclusion(self):
        wrong = {"subject": "猫", "relation": "REQUIRES",
                 "object": "火", "polarity": True}
        with self.assertRaisesRegex(ValueError, "do not prove"):
            self.archive.add(wrong, "IS_A_INHERITS_REQUIRES", "1",
                             [self.a, self.b], self.memory)

    def test_superseded_parent_makes_projection_stale(self):
        replacement = f("动物", "REQUIRES", "食物", "s3")
        memory = FactMemory([self.a, self.b, replacement], [
            FactRevision("r1", "动物", "REQUIRES", "s2", "s3",
                         "水", "食物", True, True, "correction", 1,
                         self.b.evidence, replacement.evidence)
        ])
        self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                         [self.a, self.b], self.memory)
        self.assertEqual(self.archive.reconcile(memory)[0].status, "STALE")

    def test_rejects_cyclic_transitivity_path(self):
        ab = f("甲", "IS_A", "乙", "s1")
        ba = f("乙", "IS_A", "甲", "s2")
        memory = FactMemory([ab, ba])
        with self.assertRaisesRegex(ValueError, "do not prove"):
            self.archive.add(
                {"subject": "甲", "relation": "IS_A", "object": "甲", "polarity": True},
                "IS_A_TRANSITIVITY", "1", [ab, ba], memory)

    def test_rejects_cyclic_inheritance_path(self):
        ab = f("甲", "IS_A", "乙", "s1")
        ba = f("乙", "IS_A", "甲", "s2")
        req = f("甲", "REQUIRES", "水", "s3")
        memory = FactMemory([ab, ba, req])
        with self.assertRaisesRegex(ValueError, "do not prove"):
            self.archive.add(
                {"subject": "甲", "relation": "REQUIRES", "object": "水", "polarity": True},
                "IS_A_INHERITS_REQUIRES", "1", [ab, ba, req], memory)

    
    def test_rule_registry_is_immutable_and_requires_registered_current_version(self):
        self.assertEqual(RULE_REGISTRY.current_version("IS_A_INHERITS_REQUIRES"), "1")
        with self.assertRaises(TypeError):
            RULE_REGISTRY.current_versions["IS_A_INHERITS_REQUIRES"] = "2"
        with self.assertRaises(ValueError):
            RuleRegistry(
                [RuleDefinition("R", "1", "validator", lambda conclusion, parents: True)],
                {"R": "2"})

    def test_rule_registry_rejects_malformed_definitions(self):
        invalid = [
            object(),
            RuleDefinition("", "1", "v", lambda conclusion, parents: True),
            RuleDefinition("R", "", "v", lambda conclusion, parents: True),
            RuleDefinition("R", "1", "", lambda conclusion, parents: True),
            RuleDefinition("R", "1", "v", None),
        ]
        for definition in invalid:
            with self.subTest(definition=definition):
                with self.assertRaises(ValueError):
                    RuleRegistry([definition], {})

    def test_rule_registry_rejects_invalid_current_version_mapping(self):
        with self.assertRaisesRegex(ValueError, "mapping"):
            RuleRegistry([], [])
        with self.assertRaisesRegex(ValueError, "non-empty strings"):
            RuleRegistry(
                [RuleDefinition("R", "1", "v", lambda conclusion, parents: True)],
                {"R": None})

    def test_rule_registry_rejects_duplicate_definition_identity(self):
        validator = lambda conclusion, parents: True
        definition = RuleDefinition("R", "1", "v", validator)
        with self.assertRaisesRegex(ValueError, "duplicate rule definition"):
            RuleRegistry([definition, definition], {"R": "1"})

    def test_retired_rule_version_restores_for_audit_but_is_invalidated(self):
        self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                         [self.a, self.b], self.memory)
        retired_registry = RuleRegistry(
            [RuleDefinition("IS_A_INHERITS_REQUIRES", "2", "new-validator",
                            lambda conclusion, parents: False)],
            {"IS_A_INHERITS_REQUIRES": "2"})
        restored = DerivedFactArchive.restore(
            self.archive.snapshot(), self.memory, rule_registry=retired_registry)
        self.assertEqual(restored.records[0].rule_version, "1")
        self.assertEqual(restored.reconcile(self.memory)[0].status, "INVALIDATED")

    def test_registered_historical_rule_remains_verifiable_after_current_version_changes(self):
        self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                         [self.a, self.b], self.memory)
        upgraded_registry = RuleRegistry(
            [
                RuleDefinition("IS_A_INHERITS_REQUIRES", "1", "legacy-v1",
                               lambda conclusion, parents:
                                   conclusion == self.conclusion and parents == (self.a, self.b)),
                RuleDefinition("IS_A_INHERITS_REQUIRES", "2", "current-v2",
                               lambda conclusion, parents: False),
            ],
            {"IS_A_INHERITS_REQUIRES": "2"})
        restored = DerivedFactArchive.restore(
            self.archive.snapshot(), self.memory, rule_registry=upgraded_registry)
        self.assertEqual(restored.reconcile(self.memory)[0].status, "ACTIVE")
        with self.assertRaisesRegex(ValueError, "unsupported derivation rule version"):
            restored.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                         [self.a, self.b], self.memory)


    def test_restore_rejects_parent_reference_with_extra_fields(self):
        self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                         [self.a, self.b], self.memory)
        payload = self.archive.snapshot()
        payload["records"][0]["parent_fact_refs"][0]["untrusted"] = "ignored-before"
        with self.assertRaisesRegex(ValueError, "invalid shape"):
            DerivedFactArchive.restore(payload, self.memory)

    def test_restore_rejects_parent_reference_with_missing_fields(self):
        self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                         [self.a, self.b], self.memory)
        payload = self.archive.snapshot()
        del payload["records"][0]["parent_fact_refs"][0]["evidence"]
        with self.assertRaisesRegex(ValueError, "invalid shape"):
            DerivedFactArchive.restore(payload, self.memory)

    def test_restore_rejects_malformed_conclusion(self):
        self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                         [self.a, self.b], self.memory)
        payload = self.archive.snapshot()
        payload["records"][0]["conclusion"]["polarity"] = 1
        with self.assertRaisesRegex(ValueError, "invalid derivation conclusion"):
            DerivedFactArchive.restore(payload, self.memory)

    def test_restore_rejects_boolean_sequence(self):
        self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                         [self.a, self.b], self.memory)
        payload = self.archive.snapshot()
        payload["records"][0]["created_sequence"] = True
        with self.assertRaisesRegex(ValueError, "invalid derivation identity"):
            DerivedFactArchive.restore(payload, self.memory)

    def test_archive_constructor_rejects_non_creation_status(self):
        from dataclasses import replace
        self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                         [self.a, self.b], self.memory)
        record = replace(self.archive.records[0], status="STALE")
        with self.assertRaisesRegex(ValueError, "invalid derivation record fields"):
            DerivedFactArchive("session-x", [record])

    def test_missing_parent_is_unverifiable_not_silently_active(self):
        self.archive.add(self.conclusion, "IS_A_INHERITS_REQUIRES", "1",
                         [self.a, self.b], self.memory)
        empty = FactMemory([self.a])
        self.assertEqual(self.archive.reconcile(empty)[0].status, "UNVERIFIABLE")


if __name__ == "__main__":
    unittest.main()
