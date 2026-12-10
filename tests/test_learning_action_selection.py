import unittest
from nca.learning_action_selection import (
    LearningActionOption, LearningGapRequirement, select_learning_actions,
)


class LearningActionSelectionTests(unittest.TestCase):
    def gap(self, gap_id="gap-a", required=("definition", "mechanism"), **kwargs):
        return LearningGapRequirement(gap_id, required, **kwargs)

    def action(self, action_id, outputs, cost=1, covers=("gap-a",), permissions=(), fingerprint=None):
        return LearningActionOption(action_id, covers, outputs, cost, permissions, fingerprint or action_id)

    def test_selects_highest_marginal_value_per_cost_then_replans(self):
        result = select_learning_actions(
            gaps=(self.gap(priority=2),),
            actions=(
                self.action("cheap-definition", ("definition",), cost=1),
                self.action("both", ("definition", "mechanism"), cost=3),
                self.action("mechanism", ("mechanism",), cost=1),
            ),
            available_permissions=(), budget=2, max_actions=3,
        )
        self.assertEqual(tuple(x.action_id for x in result.selected_actions),
                         ("cheap-definition", "mechanism"))
        self.assertEqual(result.budget_spent, 2)
        self.assertEqual(result.uncovered_requirements, ())
        self.assertEqual(result.stop_reason, "all declared requirements covered by selected actions or existing artifacts")

    def test_existing_artifacts_are_not_reacquired(self):
        result = select_learning_actions(
            gaps=(self.gap(existing_artifact_types=("definition",)),),
            actions=(self.action("definition-search", ("definition",)),),
            available_permissions=(), budget=4, max_actions=2,
        )
        self.assertEqual(result.selected_actions, ())
        self.assertEqual(result.uncovered_requirements, (("gap-a", "mechanism"),))
        self.assertEqual(result.rejected_actions[0].reason, "no uncovered requirement contribution")

    def test_permission_denied_action_is_not_selected(self):
        result = select_learning_actions(
            gaps=(self.gap(required=("mechanism",)),),
            actions=(self.action("remote-model", ("mechanism",), permissions=("model:invoke",)),),
            available_permissions=(), budget=4, max_actions=2,
        )
        self.assertEqual(result.selected_actions, ())
        self.assertIn("missing permissions", result.rejected_actions[0].reason)

    def test_budget_stops_without_fabricating_coverage(self):
        result = select_learning_actions(
            gaps=(self.gap(required=("definition", "mechanism")),),
            actions=(self.action("large-action", ("definition", "mechanism"), cost=5),),
            available_permissions=(), budget=2, max_actions=2,
        )
        self.assertEqual(result.budget_spent, 0)
        self.assertEqual(len(result.uncovered_requirements), 2)
        self.assertEqual(result.stop_reason, "remaining budget cannot fund any eligible action")

    def test_affordable_lower_ratio_action_is_not_blocked_by_unaffordable_best_ratio(self):
        result = select_learning_actions(
            gaps=(
                self.gap(gap_id="high", required=("rare",), priority=10),
                self.gap(gap_id="low", required=("common",), priority=1),
            ),
            actions=(
                self.action("high-value-expensive", ("rare",), cost=2, covers=("high",)),
                self.action("affordable", ("common",), cost=1, covers=("low",)),
            ),
            available_permissions=(), budget=1, max_actions=2,
        )
        self.assertEqual(tuple(item.action_id for item in result.selected_actions), ("affordable",))
        self.assertEqual(result.budget_spent, 1)
        self.assertEqual(result.uncovered_requirements, (("high", "rare"),))

    def test_rejects_duplicate_action_fingerprint(self):
        with self.assertRaisesRegex(ValueError, "fingerprints"):
            select_learning_actions(
                gaps=(self.gap(required=("definition",)),),
                actions=(self.action("a", ("definition",), fingerprint="same"),
                         self.action("b", ("definition",), fingerprint="same")),
                available_permissions=(), budget=2, max_actions=2,
            )

    def test_rejects_unknown_gap_and_duplicate_requirements(self):
        with self.assertRaisesRegex(ValueError, "unknown gap"):
            select_learning_actions(
                gaps=(self.gap(required=("definition",)),),
                actions=(self.action("a", ("definition",), covers=("missing",)),),
                available_permissions=(), budget=2, max_actions=2,
            )
        with self.assertRaisesRegex(ValueError, "must not contain duplicates"):
            select_learning_actions(
                gaps=(self.gap(required=("definition", "definition")),),
                actions=(), available_permissions=(), budget=2, max_actions=2,
            )

    def test_rejects_invalid_budget_and_cost(self):
        with self.assertRaisesRegex(ValueError, "budget"):
            select_learning_actions(gaps=(), actions=(), available_permissions=(), budget=-1, max_actions=1)
        with self.assertRaisesRegex(ValueError, "cost"):
            select_learning_actions(
                gaps=(self.gap(required=("definition",)),),
                actions=(self.action("free", ("definition",), cost=0),),
                available_permissions=(), budget=2, max_actions=2,
            )


if __name__ == "__main__":
    unittest.main()
