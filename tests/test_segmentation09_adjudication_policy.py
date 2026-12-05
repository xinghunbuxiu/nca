import unittest
from nca.segmentation09_adjudication_policy import select_adjudication_queries, select_from_target_worker_output
from nca.segmentation07_target_worker import validate_target_payload


def estimates():
    return {
        "high": {"group_id": "g-high", "calibration_count": 20,
                 "posterior_variance": 0.01, "calibration_status": "CALIBRATED"},
        "uncertain": {"group_id": "g-uncertain", "calibration_count": 1,
                      "posterior_variance": 0.12, "calibration_status": "CALIBRATED"},
        "new": {"group_id": "g-new", "calibration_count": 0,
                "posterior_variance": 0.25, "calibration_status": "UNCALIBRATED"},
        "correlated": {"group_id": "g-new", "calibration_count": 0,
                       "posterior_variance": 0.25, "calibration_status": "UNCALIBRATED"},
    }


def row(target_id, context, responses, raw=None):
    return {"target_id": target_id, "context_id": context,
            "raw_text": raw or ("raw-" + target_id),
            "response_pattern": [{"source_id": s, "response": a} for s, a in responses]}


class Segmentation09AdjudicationPolicyTests(unittest.TestCase):
    def test_disagreement_is_prioritized_over_agreement_when_other_factors_equal(self):
        rows = [
            row("agree", "c1", [("high", "UNIT"), ("high2", "UNIT")]),
            row("split", "c2", [("high", "UNIT"), ("uncertain", "NOT_UNIT")]),
        ]
        e = estimates()
        e["high2"] = dict(e["high"], group_id="g-high2")
        result = select_adjudication_queries(rows, e, budget=1)
        self.assertEqual(result["selected"][0]["target_id"], "split")

    def test_uncalibrated_source_contributes_to_priority_without_truth_claim(self):
        rows = [row("known", "c1", [("high", "UNIT")]),
                row("new", "c2", [("new", "UNIT")])]
        result = select_adjudication_queries(rows, estimates(), budget=1)
        self.assertEqual(result["selected"][0]["target_id"], "new")
        self.assertFalse(result["source_agreement_treated_as_truth"])

    def test_correlated_sources_count_once_for_reliability_uncertainty(self):
        one = row("one", "c1", [("new", "UNIT")])
        two = row("two", "c2", [("new", "UNIT"), ("correlated", "UNIT")])
        result = select_adjudication_queries([one, two], estimates(), budget=2)
        scores = {x["target_id"]: x["score_components"]["reliability_uncertainty"]
                  for x in result["selected"]}
        self.assertEqual(scores["one"], scores["two"])

    def test_blind_packet_hides_source_answers_and_scores(self):
        result = select_adjudication_queries(
            [row("x", "c", [("high", "UNIT"), ("uncertain", "NOT_UNIT")])],
            estimates(), budget=1)
        packet = result["adjudicator_packets"][0]
        self.assertEqual(set(packet), {"inquiry_id", "target_id", "raw_text", "question", "source_responses_hidden"})
        self.assertTrue(packet["source_responses_hidden"])
        self.assertEqual(packet["question"], "Independently determine whether this expression is a valid unit under the task protocol. Return UNIT, NOT_UNIT, or UNSURE. Do not infer from other systems' answers.")

    def test_budget_and_context_diversity_are_enforced(self):
        rows = [row("a", "same", [("new", "UNIT")]),
                row("b", "same", [("new", "NOT_UNIT")]),
                row("c", "other", [("new", "UNIT")])]
        result = select_adjudication_queries(rows, estimates(), budget=2)
        self.assertEqual(result["selected_count"], 2)
        self.assertEqual(len({x["context_id"] for x in result["selected"]}), 2)

    def test_previous_and_pending_queries_are_not_repeated(self):
        rows = [row("done", "c1", [("new", "UNIT")]),
                row("pending", "c2", [("new", "UNIT")]),
                row("fresh", "c3", [("new", "UNIT")])]
        result = select_adjudication_queries(rows, estimates(), budget=3,
            already_adjudicated=["done"], pending_ids=["pending"])
        self.assertEqual([x["target_id"] for x in result["selected"]], ["fresh"])

    def test_ties_are_deterministic(self):
        rows = [row("z", "z", [("new", "UNIT")]), row("a", "a", [("new", "UNIT")])]
        result = select_adjudication_queries(rows, estimates(), budget=2)
        self.assertEqual([x["target_id"] for x in result["selected"]], ["a", "z"])

    def test_unknown_source_and_duplicate_source_are_rejected(self):
        with self.assertRaises(ValueError):
            select_adjudication_queries([row("x", "c", [("missing", "UNIT")])], estimates(), budget=1)
        with self.assertRaises(ValueError):
            select_adjudication_queries([row("x", "c", [("new", "UNIT"), ("new", "NOT_UNIT")])], estimates(), budget=1)

    def test_end_to_end_join_with_segmentation07_target_worker(self):
        source_estimates = estimates()
        public_rows = [{
            "target_id": "target-1", "context_id": "ctx-1", "raw_text": "新表达"
        }]
        target_payload = {
            "schema_version": 1,
            "target_observations": [{
                "target_id": "target-1", "context_id": "ctx-1", "raw_text": "新表达",
                "responses": [
                    {"source_id": "high", "response": "UNIT"},
                    {"source_id": "uncertain", "response": "NOT_UNIT"},
                    {"source_id": "new", "response": "UNSURE"},
                ],
            }],
            "source_reliability": {
                "method": "BETA_BINOMIAL_PER_SOURCE",
                "source_estimates": source_estimates,
                "group_sizes": {"g-high": 1, "g-uncertain": 1, "g-new": 2},
            },
        }
        worker_result = validate_target_payload(target_payload)
        result = select_from_target_worker_output(
            public_rows, worker_result, source_estimates, budget=1
        )
        self.assertEqual(result["selected"][0]["target_id"], "target-1")
        self.assertEqual(result["adjudicator_packets"][0]["raw_text"], "新表达")

    def test_invalid_budget_and_duplicate_target_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            select_adjudication_queries([], estimates(), budget=-1)
        item = row("x", "c", [("new", "UNIT")])
        with self.assertRaises(ValueError):
            select_adjudication_queries([item, item], estimates(), budget=1)


if __name__ == "__main__":
    unittest.main()
