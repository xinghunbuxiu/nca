"""Deterministic smoke experiment for LEARNING-CYCLE-03."""
from nca.cognition import Observation
from nca.incremental_learning_cycle import IncrementalLearningCycle
from nca.learning_cycle import LearningCycleConfig


def main():
    initial = (
        Observation.create("base-1", "1\tB", "synthetic-base"),
        Observation.create("base-2", "2\tA", "synthetic-base"),
        Observation.create("base-4", "4\tA", "synthetic-base"),
    )
    session = IncrementalLearningCycle(
        initial_observations=initial,
        config=LearningCycleConfig(
            task_id="incremental-parity", scope="integer inputs 0..8",
            max_modulus=3, test_budget=2, probe_min=0, probe_max=8,
        ),
        execution_provider="synthetic-labelled-material",
    )
    old_ids = {rule.rule_id for rule in session.rules.values()}
    first = session.add_material(
        Observation.create("new-6", "6\tA", "synthetic-new-material")
    )
    second = session.add_material(
        Observation.create("new-3", "3\tA", "synthetic-new-material")
    )
    restored = IncrementalLearningCycle.restore(session.snapshot())
    assert len(restored.materials) == 2
    assert old_ids.issubset(restored.rules)
    assert restored.ledger.snapshot() == session.ledger.snapshot()
    assert any(item.status == "SUPPORTS" for item in first + second)
    assert any(item.status == "CHALLENGES" for item in first + second)
    assert any(item.status == "CONFLICTED"
               for item in (restored.ledger.current(cid).status for cid in old_ids))
    print({
        "initial_materials": len(initial),
        "new_materials": len(restored.materials),
        "candidate_count": len(restored.rules),
        "revision_events": len(restored.ledger.events),
        "assessments": len(restored.assessments),
        "old_candidates_preserved": len(old_ids),
        "checkpoint_replay_equal": True,
        "winner_selected": False,
        "truth_verified": False,
    })


if __name__ == "__main__":
    main()
