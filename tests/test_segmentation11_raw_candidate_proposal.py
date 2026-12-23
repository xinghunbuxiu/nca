import unittest

from experiments.segmentation11_raw_candidate_proposal import (
    ProposalError, propose_raw_candidates,
)


class RawCandidateProposalTests(unittest.TestCase):
    def setUp(self):
        self.training = {"tr-1": "甲乙甲乙", "tr-2": "丙甲乙丁", "tr-3": "戊甲乙己"}
        self.targets = {"target-1": "辛甲乙甲乙壬", "target-2": "无匹配"}

    def test_two_methods_share_exact_input_but_preserve_distinct_outputs(self):
        a = propose_raw_candidates(self.training, self.targets, method="FREQUENCY_OVERLAP",
                                   min_occurrences=3, min_distinct_observations=2)
        b = propose_raw_candidates(self.training, self.targets, method="LONGEST_MATCH",
                                   min_occurrences=3, min_distinct_observations=2)
        self.assertEqual(a["input_digest"], b["input_digest"])
        self.assertNotEqual(a["output_digest"], b["output_digest"])
        self.assertEqual(a["targets"][1]["decision_state"], "ABSTAIN")
        self.assertEqual(b["targets"][1]["abstention_reason"], "NO_ELIGIBLE_MATCH")

    def test_overlap_policy_keeps_nested_overlapping_hypotheses(self):
        result = propose_raw_candidates(self.training, self.targets,
            method="FREQUENCY_OVERLAP", min_occurrences=2,
            min_distinct_observations=2, max_length=3)
        spans = result["targets"][0]["spans"]
        self.assertTrue(any(x["start"] == 2 and x["end"] == 4 for x in spans))
        self.assertTrue(any(x["start"] == 1 and x["end"] == 3 for x in spans))
        self.assertEqual(result["claim_boundary"],
            "CONTROLLED_RAW_SUBSTRING_PROPOSAL_ONLY_NOT_LINGUISTIC_VALIDITY")

    def test_offsets_are_unicode_code_points_and_exact_substrings(self):
        training = {"a": "😀甲乙", "b": "丙😀甲乙"}
        result = propose_raw_candidates(training, {"t": "x😀甲乙"},
            method="FREQUENCY_OVERLAP", min_occurrences=2,
            min_distinct_observations=2, max_length=3)
        for span in result["targets"][0]["spans"]:
            self.assertEqual("x😀甲乙"[span["start"]:span["end"]], span["surface"])
            self.assertEqual(span["coordinate_system"],
                "UNICODE_CODEPOINT_ZERO_BASED_HALF_OPEN")

    def test_train_target_identity_leakage_is_rejected(self):
        with self.assertRaisesRegex(ProposalError, "disjoint"):
            propose_raw_candidates({"same": "甲乙"}, {"same": "甲乙"},
                                   method="FREQUENCY_OVERLAP")

    def test_exact_text_duplicate_across_train_and_target_is_rejected(self):
        with self.assertRaisesRegex(ProposalError, "duplicates"):
            propose_raw_candidates({"train": "同一段原文"}, {"target": "同一段原文"},
                                   method="FREQUENCY_OVERLAP")

    def test_training_occurrence_offsets_are_preserved(self):
        result = propose_raw_candidates(self.training, {"target": "辛甲乙甲乙壬"},
            method="FREQUENCY_OVERLAP", min_occurrences=3,
            min_distinct_observations=2)
        span = next(x for x in result["targets"][0]["spans"] if x["surface"] == "甲乙")
        self.assertTrue(span["evidence_training_occurrences"])
        for occurrence in span["evidence_training_occurrences"]:
            source = self.training[occurrence["observation_id"]]
            self.assertEqual(source[occurrence["start"]:occurrence["end"]], "甲乙")


    def test_context_provenance_is_explicit_and_counted_without_inference(self):
        contexts = {"tr-1": "context-A", "tr-2": "context-B", "tr-3": "context-C"}
        result = propose_raw_candidates(self.training, self.targets,
            method="FREQUENCY_OVERLAP", min_occurrences=3,
            min_distinct_observations=2, training_contexts=contexts)
        span = next(x for x in result["targets"][0]["spans"] if x["surface"] == "甲乙")
        self.assertEqual(span["evidence_distinct_context_count"], 3)
        self.assertEqual(span["evidence_distinct_context_ids"],
                         ["context-A", "context-B", "context-C"])
        self.assertEqual(
            {x["context_id"] for x in span["evidence_training_occurrences"]},
            set(contexts.values()))

    def test_context_metadata_rejects_unknown_observation(self):
        with self.assertRaisesRegex(ProposalError, "unknown"):
            propose_raw_candidates(self.training, self.targets,
                method="FREQUENCY_OVERLAP",
                training_contexts={"not-in-training": "context-X"})

    def test_unknown_method_and_boolean_config_are_rejected(self):
        with self.assertRaises(ProposalError):
            propose_raw_candidates(self.training, self.targets, method="MAGIC")
        with self.assertRaises(ProposalError):
            propose_raw_candidates(self.training, self.targets, method="LONGEST_MATCH",
                                   min_length=True)


if __name__ == "__main__":
    unittest.main()
