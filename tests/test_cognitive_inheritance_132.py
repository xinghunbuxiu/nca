"""Regression tests for Prototype 132: cognitive inheritance and recombination."""
import unittest

from experiments.cognitive_inheritance_132 import (
    Individual,
    reproduce,
    reproduce_cohort,
    run_experiment,
)


class CognitiveInheritance132Tests(unittest.TestCase):
    def setUp(self):
        self.inventory = ("甲", "乙", "丙", "丁")

    def make_parent(self, individual_id, left, right):
        parent = Individual(individual_id, self.inventory)
        parent.observe_sequence(f"{individual_id}-1", (left, right))
        parent.observe_sequence(f"{individual_id}-2", (left, right))
        return parent

    def test_one_episode_is_not_promoted_to_transmissible_structure(self):
        individual = Individual("A", self.inventory)
        individual.observe_sequence("episode-1", ("甲", "乙"))
        self.assertEqual(individual.own_alleles, ())
        individual.observe_sequence("episode-2", ("甲", "乙"))
        self.assertEqual(len(individual.own_alleles), 1)

    def test_two_individuals_keep_independent_experience_histories(self):
        parent_a = self.make_parent("A", "甲", "乙")
        parent_b = self.make_parent("B", "乙", "丙")
        self.assertEqual({item.owner_id for item in parent_a.experiences}, {"A"})
        self.assertEqual({item.owner_id for item in parent_b.experiences}, {"B"})
        self.assertFalse(
            set(item.episode_id for item in parent_a.experiences)
            & set(item.episode_id for item in parent_b.experiences)
        )

    def test_child_inherits_both_parental_structures_without_inheriting_episodes(self):
        parent_a = self.make_parent("A", "甲", "乙")
        parent_b = self.make_parent("B", "乙", "丙")
        child = reproduce(parent_a, parent_b, "C")

        self.assertEqual(child.generation, 1)
        self.assertEqual(child.experiences, [])
        self.assertEqual(
            {item.inherited_from for item in child.inherited_alleles},
            {"A", "B"},
        )
        inherited_origins = {
            origin
            for item in child.inherited_alleles
            for origin in item.allele.origin_episode_ids
        }
        self.assertEqual(inherited_origins, {
            "A-1", "A-2", "B-1", "B-2",
        })

    def test_cross_parent_recombination_creates_a_new_composite_path(self):
        parent_a = self.make_parent("A", "甲", "乙")
        parent_b = self.make_parent("B", "乙", "丙")
        child = reproduce(parent_a, parent_b, "C")

        paths = {item.symbols for item in child.recombined_alleles}
        self.assertIn(("甲", "乙", "丙"), paths)
        composite = next(
            item for item in child.recombined_alleles
            if item.symbols == ("甲", "乙", "丙")
        )
        self.assertEqual(len(composite.parent_allele_ids), 2)
        self.assertEqual(set(composite.origin_individual_ids), {"A", "B"})
        self.assertEqual(
            set(composite.origin_episode_ids),
            {"A-1", "A-2", "B-1", "B-2"},
        )

    def test_child_can_learn_new_association_without_rewriting_inherited_material(self):
        parent_a = self.make_parent("A", "甲", "乙")
        parent_b = self.make_parent("B", "乙", "丙")
        child = reproduce(parent_a, parent_b, "C")
        inherited_before = child.inherited_alleles
        child.observe_sequence("C-1", ("甲", "丁"))
        child.observe_sequence("C-2", ("甲", "丁"))

        self.assertEqual(child.inherited_alleles, inherited_before)
        self.assertEqual(len(child.own_alleles), 1)
        self.assertEqual(child.own_alleles[0].origin_individual_ids, ("C",))
        self.assertEqual(child.own_alleles[0].origin_episode_ids, ("C-1", "C-2"))
        self.assertEqual(
            {item.episode_id for item in child.experiences},
            {"C-1", "C-2"},
        )

    def test_inherited_material_preserves_lineage_across_two_generations(self):
        parent_a = self.make_parent("A", "甲", "乙")
        parent_b = self.make_parent("B", "乙", "丙")
        child = reproduce(parent_a, parent_b, "C")
        other = self.make_parent("D", "丁", "甲")
        grandchild = reproduce(child, other, "E")

        inherited_paths = [
            item.allele.transmission_path
            for item in grandchild.inherited_alleles
        ]
        self.assertTrue(any(path == ("A", "C", "E") for path in inherited_paths))
        self.assertTrue(any(path == ("B", "C", "E") for path in inherited_paths))
        self.assertEqual(grandchild.experiences, [])

    def test_cohort_reproduction_halves_even_generations_and_preserves_odd_member(self):
        cohort = [Individual(f"P{i}", self.inventory) for i in range(100)]
        first = reproduce_cohort(cohort, child_prefix="G1")
        self.assertEqual(len(first.children), 50)
        self.assertEqual(first.unpaired, ())

        second = reproduce_cohort(first.children, child_prefix="G2")
        self.assertEqual(len(second.children), 25)
        self.assertEqual(second.unpaired, ())

        third = reproduce_cohort(second.children, child_prefix="G3")
        self.assertEqual(len(third.children), 12)
        self.assertEqual(len(third.unpaired), 1)
        self.assertEqual(third.unpaired[0].individual_id, "G2-25")

    def test_3000_unique_single_character_stimuli_are_supported(self):
        inventory = tuple(chr(0x4E00 + index) for index in range(3000))
        individual = Individual("large-inventory", inventory)
        self.assertEqual(len(individual.stimulus_inventory), 3000)
        batch = individual.receive_batch("all-3000-at-once", inventory)
        self.assertEqual(batch.mode, "SIMULTANEOUS_BATCH")
        self.assertEqual(len(batch.symbols), 3000)
        self.assertEqual(individual.own_alleles, ())

        individual.observe_sequence("single-pair-1", (inventory[0], inventory[1]))
        individual.observe_sequence("single-pair-2", (inventory[0], inventory[1]))
        self.assertEqual(len(individual.own_alleles), 1)

    def test_simultaneous_batch_does_not_create_pairwise_relations(self):
        individual = Individual("batch-only", self.inventory)
        batch = individual.receive_batch("batch-1", self.inventory)
        self.assertEqual(batch.mode, "SIMULTANEOUS_BATCH")
        self.assertEqual(batch.symbols, self.inventory)
        self.assertEqual(individual.own_alleles, ())
        self.assertEqual(individual.genetic_material, ())

    def test_3000_symbol_sequence_recombines_without_all_pairs_scan(self):
        inventory = tuple(chr(0x4E00 + index) for index in range(3000))
        parent_a = Individual("large-A", inventory)
        parent_b = Individual("large-B", inventory)
        parent_a.receive_batch("large-A-batch", inventory)
        parent_b.receive_batch("large-B-batch", inventory)

        parent_a.observe_sequence("large-A-1", inventory)
        parent_a.observe_sequence("large-A-2", inventory)
        parent_b.observe_sequence("large-B-1", inventory)
        parent_b.observe_sequence("large-B-2", inventory)

        self.assertEqual(len(parent_a.own_alleles), 2999)
        self.assertEqual(len(parent_b.own_alleles), 2999)

        child = reproduce(parent_a, parent_b, "large-C")
        self.assertEqual(child.experiences, [])
        self.assertEqual(len(child.inherited_alleles), 5998)
        self.assertEqual(len(child.recombined_alleles), 5996)
        self.assertTrue(all(len(item.symbols) == 3 for item in child.recombined_alleles))

    def test_duplicate_episodes_and_out_of_inventory_symbols_are_rejected(self):
        individual = Individual("A", self.inventory)
        individual.receive_batch("episode-1", ("甲", "乙"))
        with self.assertRaisesRegex(ValueError, "duplicate episode_id"):
            individual.observe_sequence("episode-1", ("甲", "乙"))
        with self.assertRaisesRegex(ValueError, "outside stimulus inventory"):
            individual.observe_sequence("episode-2", ("甲", "戊"))

    def test_parents_must_be_distinct_and_share_inventory(self):
        parent_a = self.make_parent("A", "甲", "乙")
        parent_b = self.make_parent("B", "乙", "丙")
        with self.assertRaisesRegex(ValueError, "two distinct parents"):
            reproduce(parent_a, parent_a, "C")
        incompatible = Individual("X", ("甲", "乙"))
        with self.assertRaisesRegex(ValueError, "same stimulus inventory"):
            reproduce(parent_a, incompatible, "C")

    def test_demonstration_does_not_assign_semantic_meanings(self):
        result = run_experiment()
        self.assertEqual(result["recombined_paths"], [["人", "我", "们"]])
        self.assertFalse(result["semantic_meanings_assigned"])
        self.assertEqual(result["child_firsthand_episode_ids"], [
            "C-episode-1", "C-episode-2",
        ])
        self.assertEqual(result["child_own_allele_count"], 1)


if __name__ == "__main__":
    unittest.main()
