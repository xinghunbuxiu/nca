"""Illustrate permission- and budget-bounded action selection."""
from nca.learning_action_selection import (
    LearningActionOption, LearningGapRequirement, select_learning_actions,
)


def main() -> None:
    plan = select_learning_actions(
        gaps=(
            LearningGapRequirement("gap-concept", ("definition", "mechanism"), priority=2),
            LearningGapRequirement("gap-data", ("measurement",), priority=1),
        ),
        actions=(
            LearningActionOption("internal-index", ("gap-concept",), ("definition",), 1, (), "internal:concept"),
            LearningActionOption("web-reference", ("gap-data",), ("measurement",), 2, ("network:search",), "web:search:query-a"),
            LearningActionOption("model-explanation", ("gap-concept",), ("mechanism",), 3, ("model:invoke",), "model:explain:gap-concept"),
        ),
        available_permissions=("network:search",),
        budget=3,
        max_actions=3,
    )
    for item in plan.selected_actions:
        print(item)
    print("Uncovered:", plan.uncovered_requirements)
    print("Stop:", plan.stop_reason)


if __name__ == "__main__":
    main()
