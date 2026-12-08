"""FOUNDATION-07 experiment: retain candidates under an explicit noise budget."""
from nca.induction import InputOutputExample
from nca.noise_tolerant_induction import induce_noise_tolerant_rules


def main() -> None:
    noisy_training = (
        InputOutputExample(1, "B"),
        InputOutputExample(2, "A"),
        InputOutputExample(4, "B"),
    )
    strict = induce_noise_tolerant_rules(
        noisy_training, max_modulus=2, max_mismatches=0
    )
    tolerant = induce_noise_tolerant_rules(
        noisy_training, max_modulus=2, max_mismatches=1
    )
    assert strict == ()
    assert len(tolerant) >= 2
    assert all(rule.mismatch_count == 1 for rule in tolerant)
    assert all(rule.training_example_count == 3 for rule in tolerant)
    assert any(
        rule.family == "modulo"
        and rule.predict(3) == "B"
        and rule.mismatch_indices == (2,)
        for rule in tolerant
    )
    print(f"STRICT_EXACT_FIT candidates={len(strict)}")
    print(f"NOISE_BUDGET_1 candidates={len(tolerant)}")
    print("MISMATCH_COUNTS",
          sorted({rule.mismatch_count for rule in tolerant}))
    print("PRESERVED_OBSERVATIONS",
          sorted({index for rule in tolerant for index in rule.mismatch_indices}))
    print("NO_WINNER_SELECTED true")
    print("LIMIT: mismatch budget is a user/researcher-supplied tolerance, not learned noise probability")


if __name__ == "__main__":
    main()
