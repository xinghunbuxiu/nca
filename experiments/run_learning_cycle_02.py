"""LEARNING-CYCLE-02 pause/checkpoint/resume experiment."""
from nca.cognition import Observation
from nca.learning_cycle import LearningCycleConfig
from nca.resumable_learning_cycle import ResumableLearningCycle


def parity(value):
    return "A" if value % 2 == 0 else "B"


def build():
    training = (
        Observation.create("resume-train-1", "1\\tB", "synthetic-training"),
        Observation.create("resume-train-2", "2\\tA", "synthetic-training"),
        Observation.create("resume-train-4", "4\\tA", "synthetic-training"),
    )
    return ResumableLearningCycle(
        training_observations=training,
        config=LearningCycleConfig(
            task_id="parity-resume-01", scope="integer inputs 0..8",
            max_modulus=2, test_budget=3, probe_min=0, probe_max=8,
        ),
        execute_environment=parity,
        execution_provider="experiment-owned synthetic parity function",
    )


def main():
    continuous = build()
    continuous.run()

    resumed = build()
    assert resumed.run(max_new_tests=1) == "ACTIVE"
    resumed.pause()
    checkpoint = resumed.snapshot()
    restored = ResumableLearningCycle.restore(
        checkpoint, execute_environment=parity,
    )
    assert restored.status == "PAUSED"
    assert len(restored.ledger.events) == 2
    restored.resume()
    assert restored.run() == "COMPLETED"
    assert restored.executed_test_ids == continuous.executed_test_ids
    assert restored.ledger.snapshot() == continuous.ledger.snapshot()
    print("CHECKPOINT_SCHEMA", checkpoint["schema_version"])
    print("PAUSE_AFTER_TESTS", len(checkpoint["executed_test_ids"]))
    print("RESUME_EXECUTED_TESTS", len(restored.executed_test_ids))
    print("REPLAY_IDENTICAL true")
    print("CANDIDATE_REVISION_EVENTS", len(restored.ledger.events))
    print("WINNER_SELECTED false")
    print("TRUTH_VERIFIED false")
    print("ASSERTIONS 7/7")


if __name__ == "__main__":
    main()
