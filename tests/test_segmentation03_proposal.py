import copy
import unittest

from nca.segmentation03_hypotheses import CandidateHypothesisStore
from nca.segmentation03_proposal import (
    ingest_validated_proposal, public_observation_digest,
    validate_candidate_proposal,
)


class Segmentation03ProposalContractTests(unittest.TestCase):
    def setUp(self):
        self.observations = {
            "obs-a": "前文山海风后文",
            "obs-b": "前文山海风铃后文",
        }
        self.digest = public_observation_digest(self.observations)
        self.proposal = {
            "schema_version": 1,
            "input_digest": self.digest,
            "learner_id": "candidate-learner-v0",
            "run_id": "run-001",
            "candidates": [{
                "candidate_id": "cand-shf",
                "surface": "山海风",
                "occurrences": [
                    {"observation_id": "obs-a", "start": 2, "end": 5,
                     "evidence_ids": ["ev-a"]},
                    {"observation_id": "obs-b", "start": 2, "end": 5,
                     "evidence_ids": ["ev-b"]},
                ],
            }, {
                "candidate_id": "cand-sh",
                "surface": "山海",
                "occurrences": [
                    {"observation_id": "obs-b", "start": 2, "end": 4,
                     "evidence_ids": ["ev-c"]},
                ],
            }],
            "evidence": [
                {"evidence_id": "ev-a", "kind": "CONTEXT",
                 "observation_id": "obs-a", "start": 0, "end": 2},
                {"evidence_id": "ev-b", "kind": "CONTRAST",
                 "observation_id": "obs-b", "start": 5, "end": 7},
                {"evidence_id": "ev-c", "kind": "RECURRENCE",
                 "observation_id": "obs-b", "start": 0, "end": 2},
            ],
        }

    def test_valid_proposal_preserves_overlap_and_input_binding(self):
        result = validate_candidate_proposal(self.observations, self.proposal)
        self.assertEqual(result["candidate_count"], 2)
        self.assertEqual(result["occurrence_count"], 3)
        store = CandidateHypothesisStore(self.observations)
        self.assertEqual(ingest_validated_proposal(store, result), 3)
        self.assertEqual(len(store.occurrences()), 3)
        self.assertEqual(store.occurrences()[1].surface, "山海风")
        self.assertEqual(store.occurrences()[2].surface, "山海")

    def test_empty_proposal_is_a_valid_abstention(self):
        proposal = copy.deepcopy(self.proposal)
        proposal["candidates"] = []
        proposal["evidence"] = []
        result = validate_candidate_proposal(self.observations, proposal)
        self.assertTrue(result["is_empty_proposal"])
        self.assertEqual(result["candidate_count"], 0)

    def test_digest_is_order_independent_but_content_sensitive(self):
        reversed_observations = dict(reversed(list(self.observations.items())))
        self.assertEqual(public_observation_digest(self.observations),
                         public_observation_digest(reversed_observations))
        changed = dict(self.observations)
        changed["obs-a"] += "新增"
        self.assertNotEqual(public_observation_digest(self.observations),
                            public_observation_digest(changed))

    def test_rejects_stale_or_wrong_input_digest(self):
        proposal = copy.deepcopy(self.proposal)
        proposal["input_digest"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "input_digest"):
            validate_candidate_proposal(self.observations, proposal)

    def test_rejects_extra_fields_that_could_smuggle_hidden_metadata(self):
        proposal = copy.deepcopy(self.proposal)
        proposal["hidden_gold"] = {"obs-a": [2, 5]}
        with self.assertRaisesRegex(ValueError, "top-level schema"):
            validate_candidate_proposal(self.observations, proposal)

    def test_rejects_surface_not_matching_source_span(self):
        proposal = copy.deepcopy(self.proposal)
        proposal["candidates"][0]["surface"] = "错误词"
        with self.assertRaisesRegex(ValueError, "does not match"):
            validate_candidate_proposal(self.observations, proposal)

    def test_rejects_unknown_observation_and_out_of_range_span(self):
        proposal = copy.deepcopy(self.proposal)
        proposal["candidates"][0]["occurrences"][0]["observation_id"] = "gold-leak"
        with self.assertRaisesRegex(ValueError, "unknown observation"):
            validate_candidate_proposal(self.observations, proposal)
        proposal = copy.deepcopy(self.proposal)
        proposal["candidates"][0]["occurrences"][0]["end"] = 999
        with self.assertRaisesRegex(ValueError, "out of range"):
            validate_candidate_proposal(self.observations, proposal)

    def test_rejects_missing_or_duplicate_evidence_references(self):
        proposal = copy.deepcopy(self.proposal)
        proposal["candidates"][0]["occurrences"][0]["evidence_ids"] = ["missing"]
        with self.assertRaisesRegex(ValueError, "existing evidence"):
            validate_candidate_proposal(self.observations, proposal)
        proposal = copy.deepcopy(self.proposal)
        proposal["candidates"][0]["occurrences"][0]["evidence_ids"] = ["ev-a", "ev-a"]
        with self.assertRaisesRegex(ValueError, "existing evidence"):
            validate_candidate_proposal(self.observations, proposal)

    def test_rejects_duplicate_occurrence_even_under_different_candidate_ids(self):
        proposal = copy.deepcopy(self.proposal)
        proposal["candidates"][1]["surface"] = "山海风"
        proposal["candidates"][1]["occurrences"][0].update(start=2, end=5)
        with self.assertRaisesRegex(ValueError, "duplicate candidate occurrence"):
            validate_candidate_proposal(self.observations, proposal)

    def test_rejects_duplicate_evidence_ids_and_invalid_evidence_spans(self):
        proposal = copy.deepcopy(self.proposal)
        proposal["evidence"][1]["evidence_id"] = "ev-a"
        with self.assertRaisesRegex(ValueError, "unique"):
            validate_candidate_proposal(self.observations, proposal)
        proposal = copy.deepcopy(self.proposal)
        proposal["evidence"][0]["end"] = 999
        with self.assertRaisesRegex(ValueError, "evidence span"):
            validate_candidate_proposal(self.observations, proposal)

    def test_rejects_duplicate_candidate_ids_and_unknown_evidence_kind(self):
        proposal = copy.deepcopy(self.proposal)
        proposal["candidates"][1]["candidate_id"] = "cand-shf"
        with self.assertRaisesRegex(ValueError, "candidate IDs"):
            validate_candidate_proposal(self.observations, proposal)
        proposal = copy.deepcopy(self.proposal)
        proposal["evidence"][0]["kind"] = "GOLD_LABEL"
        with self.assertRaisesRegex(ValueError, "evidence kind"):
            validate_candidate_proposal(self.observations, proposal)


if __name__ == "__main__":
    unittest.main()
