import unittest

from nca.learning_strategy_evaluation import (
    StrategyEvaluationCriteria,
    StrategyTaskOutcome,
    evaluate_strategy_pair,
)


class LearningStrategyEvaluationTests(unittest.TestCase):
    def criteria(self, minimum=3):
        return StrategyEvaluationCriteria(
            minimum_paired_tasks=minimum,
            minimum_mean_direct_gain=0.05,
            minimum_mean_transfer_gain=0.08,
            maximum_mean_cost_increase=1.0,
        )

    def rows(self, candidate_direct, candidate_transfer, candidate_cost=None):
        if candidate_cost is None:
            candidate_cost = [5, 5, 5]
        rows = []
        for index in range(3):
            task = f"task-{index + 1}"
            rows.append(StrategyTaskOutcome("baseline", task, 0.5, 0.4, 5))
            rows.append(StrategyTaskOutcome(
                "candidate", task, candidate_direct[index],
                candidate_transfer[index], candidate_cost[index],
            ))
        return rows

    def test_candidate_meets_all_criteria_but_is_not_auto_promoted(self):
        result = evaluate_strategy_pair(
            baseline_strategy_id="baseline",
            candidate_strategy_id="candidate",
            outcomes=self.rows(
                [0.6, 0.6, 0.6], [0.5, 0.5, 0.5], [5, 5, 5],
            ),
            criteria=self.criteria(),
        )
        self.assertEqual(result.recommendation, "CANDIDATE_FOR_REVIEW")
        self.assertAlmostEqual(result.mean_direct_gain, 0.1)
        self.assertAlmostEqual(result.mean_transfer_gain, 0.1)
        self.assertFalse(result.automatic_promotion)

    def test_too_few_paired_tasks_is_insufficient(self):
        result = evaluate_strategy_pair(
            baseline_strategy_id="baseline",
            candidate_strategy_id="candidate",
            outcomes=self.rows([0.6, 0.6, 0.6], [0.5, 0.5, 0.5])[:4],
            criteria=self.criteria(minimum=3),
        )
        self.assertEqual(result.recommendation, "INSUFFICIENT_EVIDENCE")

    def test_mixed_direct_transfer_or_cost_result_is_not_promoted(self):
        result = evaluate_strategy_pair(
            baseline_strategy_id="baseline",
            candidate_strategy_id="candidate",
            outcomes=self.rows(
                [0.7, 0.7, 0.7], [0.42, 0.42, 0.42], [8, 8, 8],
            ),
            criteria=self.criteria(),
        )
        self.assertEqual(result.recommendation, "MIXED_RESULT")
        self.assertIn("TRANSFER_GAIN_BELOW_THRESHOLD", result.rationale)
        self.assertIn("COST_INCREASE_ABOVE_THRESHOLD", result.rationale)

    def test_candidate_worse_on_both_learning_measures_retains_baseline(self):
        result = evaluate_strategy_pair(
            baseline_strategy_id="baseline",
            candidate_strategy_id="candidate",
            outcomes=self.rows(
                [0.4, 0.4, 0.4], [0.3, 0.3, 0.3],
            ),
            criteria=self.criteria(),
        )
        self.assertEqual(result.recommendation, "RETAIN_BASELINE")

    def test_task_sets_must_match_exactly(self):
        rows = self.rows([0.6, 0.6, 0.6], [0.5, 0.5, 0.5])
        rows.pop()
        with self.assertRaisesRegex(ValueError, "exactly the same"):
            evaluate_strategy_pair(
                baseline_strategy_id="baseline",
                candidate_strategy_id="candidate",
                outcomes=rows,
                criteria=self.criteria(),
            )

    def test_duplicate_strategy_task_pair_is_rejected(self):
        rows = self.rows([0.6, 0.6, 0.6], [0.5, 0.5, 0.5])
        rows.append(rows[0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            evaluate_strategy_pair(
                baseline_strategy_id="baseline",
                candidate_strategy_id="candidate",
                outcomes=rows,
                criteria=self.criteria(),
            )

    def test_unrelated_strategy_is_rejected(self):
        rows = self.rows([0.6, 0.6, 0.6], [0.5, 0.5, 0.5])
        rows.append(StrategyTaskOutcome("other", "task-4", 0.5, 0.5, 5))
        with self.assertRaisesRegex(ValueError, "unrelated"):
            evaluate_strategy_pair(
                baseline_strategy_id="baseline",
                candidate_strategy_id="candidate",
                outcomes=rows,
                criteria=self.criteria(),
            )

    def test_invalid_scores_and_cost_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "between 0 and 1"):
            StrategyTaskOutcome("baseline", "task", 1.2, 0.5, 1).validate()
        with self.assertRaisesRegex(ValueError, "non-negative integer"):
            StrategyTaskOutcome("baseline", "task", 0.5, 0.5, -1).validate()


if __name__ == "__main__":
    unittest.main()
