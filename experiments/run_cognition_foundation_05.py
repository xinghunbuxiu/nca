"""Run the bounded learner-generated hypothesis experiment.

No evaluator rule is passed to the learner. The hidden rule is supplied only to
the controlled environment; training examples and probe declarations are
learner-visible.
"""
from nca.cognition import Observation
from nca.controlled_environment import HiddenRuleEnvironment
from nca.hypotheses import Hypothesis
from nca.induction import (
    InputOutputExample,
    derive_discriminating_proposals,
    induce_candidate_rules,
)
from nca.learning_episode import run_bounded_episode


TRAINING = (
    InputOutputExample(1, "B"),
    InputOutputExample(2, "A"),
    InputOutputExample(4, "A"),
)


def run_case(environment_id: str, hidden_rule):
    rules = induce_candidate_rules(TRAINING, max_modulus=2)
    hypotheses = tuple(
        Hypothesis(
            hypothesis_id=rule.rule_id,
            question_id="numeric-output-rule",
            claim=f"Output follows {rule.family} rule with parameters {rule.parameters}",
            prediction="See the rule's derived predictions for each probe",
            scope="Integer inputs covered by the modulo-2 / one-cut threshold grammar",
        )
        for rule in rules
    )
    proposals = derive_discriminating_proposals(
        rules, (("probe-3", 3),), question_id="numeric-output-rule"
    )
    environment = HiddenRuleEnvironment(
        environment_id=environment_id,
        hidden_rule=hidden_rule,
        test_inputs={"probe-3": 3},
    )
    initial = tuple(
        Observation.create(
            observation_id=f"{environment_id}:train:{row.input_value}",
            content=f"input={row.input_value}; observed_output={row.output_value}",
            source_id="training-material",
            modality="controlled_observation",
        )
        for row in TRAINING
    )
    record, report = run_bounded_episode(
        hypotheses=hypotheses,
        proposals=proposals,
        initial_observations=initial,
        execute_test=environment.execute,
        test_budget=1,
    )
    return record, report


def main() -> None:
    parity_record, parity_report = run_case(
        "hidden-parity",
        lambda value: "A" if value % 2 == 0 else "B",
    )
    threshold_record, threshold_report = run_case(
        "hidden-threshold",
        lambda value: "B" if value <= 1 else "A",
    )
    parity_relations = {
        item.hypothesis_id: item.relation for item in parity_record.evidence
    }
    threshold_relations = {
        item.hypothesis_id: item.relation for item in threshold_record.evidence
    }
    assert parity_relations == {
        "modulo-2": "SUPPORTS",
        "threshold-1": "CHALLENGES",
    }
    assert threshold_relations == {
        "modulo-2": "CHALLENGES",
        "threshold-1": "SUPPORTS",
    }
    assert parity_report.used_test_ids == ("probe-3",)
    assert threshold_report.used_test_ids == ("probe-3",)
    assert len(parity_report.observations) == 4
    assert len(threshold_report.observations) == 4
    print("PASS: learner induced two fitting candidates from training observations")
    print("PASS: learner derived probe-3 predictions without seeing hidden rule")
    print("PASS: evaluator worlds reversed evidence polarity as expected")
    print("LIMIT: only modulo-2 and one-cut threshold rules were in the grammar")
    print("LIMIT: one held-out probe is a controlled demonstration, not generalization evidence")


if __name__ == "__main__":
    main()
