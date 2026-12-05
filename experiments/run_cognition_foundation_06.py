"""FOUNDATION-06 adversarial diagnostics for the FOUNDATION-05 learner."""
from nca.induction import InputOutputExample, induce_candidate_rules
from nca.induction_evaluation import EvaluationCase, evaluate_rule_set


def main() -> None:
    clean_training = (
        InputOutputExample(1, "B"),
        InputOutputExample(2, "A"),
        InputOutputExample(4, "A"),
    )
    clean_rules = induce_candidate_rules(clean_training, max_modulus=2)
    assert {rule.rule_id for rule in clean_rules} == {"modulo-2", "threshold-1"}

    shifted = evaluate_rule_set(
        clean_rules,
        tuple(EvaluationCase(value, "B" if value % 2 else "A")
              for value in (7, 9, 11, 12)),
    )
    assert shifted.coverage == 1.0
    assert shifted.correct_rule_predictions == 5
    assert shifted.total_rule_predictions == 8

    out_of_grammar = evaluate_rule_set(
        clean_rules, (EvaluationCase(3, "C"),)
    )
    assert out_of_grammar.coverage == 1.0
    assert out_of_grammar.correct_rule_predictions == 0

    partial_rules = induce_candidate_rules((
        InputOutputExample(2, "A"),
        InputOutputExample(4, "A"),
    ), max_modulus=3)
    partial = evaluate_rule_set(partial_rules, (EvaluationCase(3, "B"),))
    assert partial.coverage == 0.0

    noisy_rules = induce_candidate_rules((
        InputOutputExample(1, "B"),
        InputOutputExample(2, "A"),
        InputOutputExample(4, "B"),
    ), max_modulus=2)
    assert noisy_rules == ()

    print("DISTRIBUTION_SHIFT",
          f"candidates={shifted.candidate_count}",
          f"coverage={shifted.coverage:.3f}",
          f"accuracy_when_covered={shifted.accuracy_when_covered:.3f}",
          f"correct={shifted.correct_rule_predictions}/{shifted.total_rule_predictions}")
    print("OUT_OF_GRAMMAR",
          f"coverage={out_of_grammar.coverage:.3f}",
          f"accuracy_when_covered={out_of_grammar.accuracy_when_covered:.3f}")
    print("PARTIAL_COVERAGE",
          f"candidates={partial.candidate_count}",
          f"coverage={partial.coverage:.3f}")
    print("NOISY_LABEL",
          f"clean_candidates={len(clean_rules)}",
          f"noisy_candidates={len(noisy_rules)}")
    print("CONCLUSION: high coverage can coexist with zero correctness outside the grammar")
    print("CONCLUSION: exact-fit induction is brittle to a single contradictory label")
    print("CONCLUSION: unknown predictions must remain unknown; no fallback guessing")


if __name__ == "__main__":
    main()
