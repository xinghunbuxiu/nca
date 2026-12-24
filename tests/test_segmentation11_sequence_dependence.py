import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from experiments.run_segmentation11_sequence_dependence import load_text_splits
from experiments.segmentation11_sequence_dependence import (
    run_sequence_dependence_diagnostic,
    shuffle_lexical_runs,
)


class Segmentation11SequenceDependenceTests(unittest.TestCase):
    def setUp(self):
        self.training = {
            "tr-1": "山海风吹过山谷。",
            "tr-2": "远处山海风记录远方。",
            "tr-3": "听说山海风来到海边。",
            "tr-4": "山海风穿过山海之间。",
        }
        self.targets = {
            "te-1": "山海风铃来到远方。",
            "te-2": "海风吹过山海。",
            "te-3": "龘龘龘。",
        }

    def test_shuffle_is_deterministic_and_preserves_nonlexical_positions(self):
        source = "山海风，吹过 山谷！"
        first = shuffle_lexical_runs(source, 17)
        second = shuffle_lexical_runs(source, 17)
        self.assertEqual(first, second)
        self.assertEqual(len(first), len(source))
        for index, char in enumerate(source):
            if char.isspace() or char in "，！":
                self.assertEqual(first[index], char)
        self.assertEqual(Counter(first.replace("，", "").replace("！", "").replace(" ", "")),
                         Counter(source.replace("，", "").replace("！", "").replace(" ", "")))

    def test_null_replicates_report_effective_shuffle_magnitude(self):
        result = run_sequence_dependence_diagnostic(
            self.training, self.targets, seeds=[3, 7, 11],
            min_occurrences=2, min_distinct_observations=2,
            min_left_context_diversity=1, min_right_context_diversity=1,
        )
        null = result["null_control"]
        self.assertEqual(
            null["effective_shuffle_replicate_count"] + null["no_op_replicate_count"],
            null["seed_count"],
        )
        self.assertEqual(
            null["scalar_distributions"]["changed_observation_count"]["count"], 3
        )
        self.assertEqual(
            null["scalar_distributions"]["changed_codepoint_count"]["count"], 3
        )
        for replicate in null["runs"]:
            self.assertGreaterEqual(replicate["changed_observation_count"], 0)
            self.assertGreaterEqual(replicate["changed_codepoint_count"], 0)
            self.assertEqual(
                replicate["is_noop_replicate"],
                replicate["changed_codepoint_count"] == 0,
            )

    def test_diagnostic_is_deterministic_and_keeps_all_targets(self):
        kwargs = {"seeds": [3, 7, 11], "min_occurrences": 2,
                  "min_distinct_observations": 2,
                  "min_left_context_diversity": 1,
                  "min_right_context_diversity": 1}
        first = run_sequence_dependence_diagnostic(self.training, self.targets, **kwargs)
        second = run_sequence_dependence_diagnostic(self.training, self.targets, **kwargs)
        self.assertEqual(first, second)
        self.assertEqual(first["null_control"]["seed_count"], 3)
        self.assertEqual(set(first["observed"]["target_outputs"]), set(self.targets))
        self.assertEqual(first["observed"]["no_proposal_target_count"], 1)

    def test_all_projected_candidates_are_exact_target_substrings(self):
        result = run_sequence_dependence_diagnostic(
            self.training, self.targets, seeds=[1, 2],
            min_occurrences=2, min_distinct_observations=2,
            min_left_context_diversity=1, min_right_context_diversity=1,
        )
        for oid, spans in result["observed"]["target_outputs"].items():
            for span in spans:
                self.assertEqual(
                    self.targets[oid][span["start"]:span["end"]],
                    span["surface"],
                )

    def test_candidate_inventory_is_lexical_and_reports_unseen_adjacent_pairs(self):
        result = run_sequence_dependence_diagnostic(
            self.training, self.targets, seeds=[5, 9],
            min_occurrences=2, min_distinct_observations=2,
            min_left_context_diversity=1, min_right_context_diversity=1,
        )
        observed = result["observed"]
        self.assertEqual(
            observed["multi_codepoint_candidate_count"],
            sum(len(row["surface"]) > 1 for row in observed["candidate_inventory"]),
        )
        self.assertEqual(
            result["null_control"]["scalar_distributions"]["multi_codepoint_candidate_count"]["count"],
            2,
        )
        for candidate in observed["candidate_inventory"]:
            self.assertTrue(candidate["surface"])
            self.assertTrue(all(
                __import__("unicodedata").category(char)[0] in {"L", "N"}
                or (
                    index > 0
                    and __import__("unicodedata").category(char)[0] == "M"
                )
                for index, char in enumerate(candidate["surface"])
            ))
        pairs = observed["target_adjacencies"]
        self.assertEqual(observed["target_adjacent_candidate_pair_count"], len(pairs))
        self.assertEqual(
            observed["target_unseen_adjacent_candidate_pair_count"],
            sum(not row["seen_adjacent_in_training"] for row in pairs),
        )
        for row in pairs:
            self.assertEqual(row["left"]["end"], row["right"]["start"])

    def test_p1_loader_passes_only_id_split_and_sentence(self):
        rows = [
            {"id": "a", "split": "train", "sentence": "连续文本甲",
             "gold_fact": {"secret": "must not reach generator"},
             "phenomenon": "not an input"},
            {"id": "b", "split": "test", "sentence": "连续文本乙",
             "gold_fact": {"secret": "must not reach generator"}},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.jsonl"
            path.write_text(
                "\n".join(json.dumps(row, ensure_ascii=False) for row in rows),
                encoding="utf-8",
            )
            training, targets = load_text_splits(path)
        self.assertEqual(training, {"a": "连续文本甲"})
        self.assertEqual(targets, {"b": "连续文本乙"})

    def test_candidate_cap_is_applied_after_lexical_filtering(self):
        result = run_sequence_dependence_diagnostic(
            {"a": "abcXabcY", "b": "abcZabcW"},
            {"t": "abcQabc"},
            seeds=[1, 2],
            min_length=1,
            max_length=3,
            min_occurrences=2,
            min_distinct_observations=2,
            min_left_context_diversity=1,
            min_right_context_diversity=1,
            max_candidates=1,
        )
        observed = result["observed"]
        self.assertEqual(observed["candidate_count"], 1)
        self.assertGreater(observed["eligible_candidate_count_before_cap"], 1)
        self.assertEqual(len(observed["candidate_inventory"]), 1)

    def test_authored_composition_control_detects_unseen_adjacent_pair(self):
        from experiments.run_segmentation11_sequence_dependence import load_text_splits

        fixture = Path(__file__).resolve().parents[1] / "data" / "seg11_composition_transfer_control_01.jsonl"
        training, targets = load_text_splits(fixture)
        result = run_sequence_dependence_diagnostic(
            training,
            targets,
            seeds=[2, 5, 11, 19],
            min_length=2,
            max_length=2,
            min_occurrences=4,
            min_distinct_observations=4,
            min_left_context_diversity=2,
            min_right_context_diversity=2,
            max_candidates=16,
        )
        observed = result["observed"]
        surfaces = {row["surface"] for row in observed["candidate_inventory"]}
        self.assertEqual(surfaces, {"青岚", "白石"})
        self.assertEqual(observed["target_adjacent_candidate_pair_count"], 2)
        self.assertEqual(observed["target_unseen_adjacent_candidate_pair_count"], 2)
        self.assertTrue(all(
            not row["seen_adjacent_in_training"]
            for row in observed["target_adjacencies"]
        ))

    def test_training_and_target_ids_must_be_disjoint(self):
        with self.assertRaisesRegex(ValueError, "disjoint"):
            run_sequence_dependence_diagnostic(
                {"same": "山海风"}, {"same": "山海风铃"}, seeds=[1]
            )

    def test_seed_list_must_be_unique_and_nonempty(self):
        with self.assertRaisesRegex(ValueError, "seeds"):
            run_sequence_dependence_diagnostic(self.training, self.targets, seeds=[])
        with self.assertRaisesRegex(ValueError, "seeds"):
            run_sequence_dependence_diagnostic(self.training, self.targets, seeds=[1, 1])

    def test_null_replicates_preserve_each_observations_length(self):
        result = run_sequence_dependence_diagnostic(
            self.training, self.targets, seeds=[13, 29],
            min_occurrences=2, min_distinct_observations=2,
            min_left_context_diversity=1, min_right_context_diversity=1,
        )
        self.assertEqual(len(result["null_control"]["runs"]), 2)
        self.assertTrue(all(
            row["training_input_digest"]
            for row in result["null_control"]["runs"]
        ))
        self.assertEqual(
            result["null_control"]["scalar_distributions"]["candidate_count"]["count"],
            2,
        )


if __name__ == "__main__":
    unittest.main()
