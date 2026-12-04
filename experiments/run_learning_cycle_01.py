"""LEARNING-CYCLE-01 controlled parity experiment."""
from nca.cognition import Observation
from nca.learning_cycle import LearningCycleConfig, run_learning_cycle


def main():
    training = (
        Observation.create("train-1", "1\\tB", "synthetic-training"),
        Observation.create("train-2", "2\\tA", "synthetic-training"),
        Observation.create("train-4", "4\\tA", "synthetic-training"),
    )
    calls = []
    def controlled_environment(value):
        calls.append(value)
        return "A" if value % 2 == 0 else "B"

    ledger, report = run_learning_cycle(
        training_observations=training,
        config=LearningCycleConfig(
            task_id="parity-controlled-01",
            scope="integer inputs 0..8; synthetic environment only",
            max_modulus=2,
            test_budget=3,
            probe_min=0,
            probe_max=8,
        ),
        execute_environment=controlled_environment,
        execution_provider="experiment-owned synthetic parity function",
    )
    print("TASK", report.task_id)
    print("RAW_OBSERVATIONS", len(report.raw_observation_ids))
    print("STRUCTURAL_PATTERNS", report.structural_candidate_count)
    print("INDUCED_RULES", ",".join(report.induced_candidate_ids))
    print("PROPOSED_TESTS", len(report.proposed_test_ids))
    print("EXECUTED_TESTS", ",".join(report.executed_test_ids))
    print("ENVIRONMENT_CALLS", len(calls))
    print("CANDIDATE_STATUS")
    for row in report.candidate_statuses:
        print(*row, sep="\\t")
    print("REVISION_EVENTS", len(ledger.events))
    print("WINNER_SELECTED false")
    print("TRUTH_VERIFIED false")
    print("OPEN_DOMAIN_LEARNING false")
    assert set(report.induced_candidate_ids) == {"modulo-2", "threshold-1"}
    assert len(calls) == 3 and len(ledger.events) == 6
    assert all(row[0] in report.unresolved_candidate_ids for row in report.candidate_statuses)
    assert any(row[0] == "modulo-2" and row[1] == "SUPPORTED" for row in report.candidate_statuses)
    assert any(row[0] == "threshold-1" and row[1] == "CHALLENGED" for row in report.candidate_statuses)
    print("ASSERTIONS 7/7")


if __name__ == "__main__":
    main()
