import tempfile
import unittest
from pathlib import Path

from experiments.run_segmentation11_composition_transfer import load_fixture
from experiments.segmentation11_sequence_dependence import (
    run_sequence_dependence_diagnostic,
)


FIXTURE = Path("data/seg11_composition_transfer_fixture_v1.jsonl")


class Segmentation11CompositionTransferTests(unittest.TestCase):
    def test_fixture_has_disjoint_source_families_and_raw_text_only_inputs(self):
        training, targets, manifest = load_fixture(FIXTURE)
        self.assertEqual(len(training), 12)
        self.assertEqual(len(targets), 4)
        self.assertEqual(manifest["source_family_overlap_count"], 0)
        self.assertEqual(
            manifest["generator_fields"], ["observation_id", "raw_sentence"]
        )
        self.assertFalse(manifest["source_family_ids_passed_to_generator"])
        self.assertFalse(manifest["gold_boundaries_or_labels_passed_to_generator"])

    def test_frozen_candidate_inventory_transfers_to_unseen_adjacent_pairs(self):
        training, targets, _ = load_fixture(FIXTURE)
        result = run_sequence_dependence_diagnostic(
            training,
            targets,
            seeds=tuple(range(32)),
            min_length=2,
            max_length=2,
            min_occurrences=3,
            min_distinct_observations=3,
            min_left_context_diversity=2,
            min_right_context_diversity=2,
            max_candidates=64,
        )
        observed = result["observed"]
        self.assertGreater(observed["multi_codepoint_candidate_count"], 0)
        self.assertEqual(observed["target_adjacent_candidate_pair_count"], 4)
        self.assertEqual(observed["target_unseen_adjacent_candidate_pair_count"], 4)
        self.assertEqual(observed["no_proposal_target_count"], 0)
        for row in observed["target_adjacencies"]:
            self.assertFalse(row["seen_adjacent_in_training"])
            self.assertEqual(row["left"]["end"], row["right"]["start"])

    def test_adversarial_fixture_rejects_context_fixed_decoy_and_transfers_motifs(self):
        training, targets, manifest = load_fixture(
            Path("data/seg11_adversarial_composition_fixture_v1.jsonl")
        )
        result = run_sequence_dependence_diagnostic(
            training,
            targets,
            seeds=tuple(range(32)),
            min_length=2,
            max_length=2,
            min_occurrences=4,
            min_distinct_observations=4,
            min_left_context_diversity=2,
            min_right_context_diversity=2,
            max_candidates=64,
        )
        observed = result["observed"]
        surfaces = {row["surface"] for row in observed["candidate_inventory"]}
        self.assertTrue({"岚川", "星港", "木桥"}.issubset(surfaces))
        self.assertNotIn("雨云", surfaces)
        self.assertEqual(observed["target_adjacent_candidate_pair_count"], 4)
        self.assertEqual(observed["target_unseen_adjacent_candidate_pair_count"], 4)
        self.assertEqual(manifest["source_family_overlap_count"], 0)
        self.assertFalse(result["gold_labels_used"])

    def test_variable_length_candidates_and_overlapping_target_hypotheses_are_preserved(self):
        fixture = Path("data/seg11_variable_length_overlap_fixture_v1.jsonl")
        training, targets, manifest = load_fixture(fixture)
        result = run_sequence_dependence_diagnostic(
            training, targets, seeds=tuple(range(32)),
            min_length=2, max_length=3,
            min_occurrences=4, min_distinct_observations=4,
            min_left_context_diversity=2, min_right_context_diversity=2,
            max_candidates=64,
        )
        observed = result["observed"]
        by_surface = {row["surface"]: row for row in observed["candidate_inventory"]}
        self.assertTrue({"云舟", "舟港", "青石桥"}.issubset(by_surface))
        self.assertNotIn("雨云", by_surface)
        self.assertEqual({by_surface[s]["codepoint_length"] for s in ("云舟", "舟港")}, {2})
        self.assertEqual(by_surface["青石桥"]["codepoint_length"], 3)
        overlap_spans = observed["target_outputs"]["vl-te-overlap"]
        self.assertEqual(
            {(row["surface"], row["start"], row["end"]) for row in overlap_spans},
            {("云舟", 0, 2), ("舟港", 1, 3)},
        )
        self.assertEqual(observed["target_adjacent_candidate_pair_count"], 2)
        self.assertEqual(observed["target_unseen_adjacent_candidate_pair_count"], 2)
        self.assertEqual(manifest["source_family_overlap_count"], 0)
        self.assertFalse(result["gold_labels_used"])

    def test_fixture_rejects_source_family_leakage(self):
        raw = FIXTURE.read_text(encoding="utf-8").splitlines()
        rows = [__import__("json").loads(line) for line in raw]
        rows[-1]["source_family_id"] = rows[0]["source_family_id"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "leaky.jsonl"
            path.write_text(
                "\n".join(__import__("json").dumps(row, ensure_ascii=False) for row in rows),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate source family"):
                load_fixture(path)


if __name__ == "__main__":
    unittest.main()
