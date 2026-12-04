"""FOUNDATION-08: new observations append revisions without erasing history."""
from nca.cognition import Observation
from nca.induction import InputOutputExample, induce_candidate_rules
from nca.candidate_revision import (
    CandidateRevisionEvent, CandidateRevisionLedger, CandidateSpec,
)


def main() -> None:
    training = (
        InputOutputExample(1, "B"),
        InputOutputExample(2, "A"),
        InputOutputExample(4, "A"),
    )
    rules = induce_candidate_rules(training, max_modulus=2)
    by_family = {rule.family: rule for rule in rules}
    modulo = by_family["modulo"]
    threshold = by_family["threshold"]
    assert modulo.predict(3) == "B"
    assert threshold.predict(3) == "A"

    ledger = CandidateRevisionLedger((
        CandidateSpec(modulo.rule_id, "induction-v1:" + modulo.rule_id, "integer inputs"),
        CandidateSpec(threshold.rule_id, "induction-v1:" + threshold.rule_id, "integer inputs"),
    ))
    outcomes = ((3, "B"), (5, "A"))
    for test_index, (value, observed) in enumerate(outcomes, start=1):
        observation = Observation.create(
            observation_id=f"heldout-{test_index}",
            content=f"input={value}; observed_output={observed}",
            source_id="foundation-08-controlled-evaluator",
            modality="controlled_environment",
        )
        for rule in (modulo, threshold):
            ledger.append(CandidateRevisionEvent(
                event_id=f"test-{test_index}:{rule.rule_id}",
                candidate_id=rule.rule_id,
                test_id=f"probe-{value}",
                observation=observation,
                predicted_outcome=rule.predict(value),
                observed_outcome=observed,
            ))

    assert all(ledger.current(rule.rule_id).status == "CONFLICTED"
               for rule in (modulo, threshold))
    assert all(len(ledger.history(rule.rule_id)) == 3 for rule in (modulo, threshold))
    restored = CandidateRevisionLedger.restore(ledger.snapshot())
    assert restored.snapshot() == ledger.snapshot()
    print("CANDIDATES", len(rules))
    print("REVISION_COUNTS", [len(ledger.history(rule.rule_id)) for rule in rules])
    print("FINAL_STATUSES", [ledger.current(rule.rule_id).status for rule in rules])
    print("ALL_EVIDENCE_EVENTS", len(ledger.events))
    print("REPLAY_IDENTICAL", restored.snapshot() == ledger.snapshot())
    print("WINNER_SELECTED false")
    print("LIMIT: controlled integer rule fixture only; statuses summarize local prediction matches, not truth")


if __name__ == "__main__":
    main()
