"""Bounded end-to-end learning cycle for a declared numeric rule language.

Raw text observations are parsed by an explicit tabular adapter. Candidate
rules are induced in a finite grammar, discriminating probes are ranked, an
injected environment executes probes, and immutable evidence revisions are
recorded. This is not an open-domain or natural-language learner.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Callable, Iterable

from nca.candidate_discovery import CandidateDiscoveryConfig, discover_candidates
from nca.candidate_revision import (
    CandidateRevisionEvent, CandidateRevisionLedger, CandidateSpec,
)
from nca.cognition import Observation
from nca.induction import (
    InputOutputExample, derive_discriminating_proposals, induce_candidate_rules,
)


@dataclass(frozen=True)
class LearningCycleConfig:
    task_id: str
    scope: str
    model_version: str = "nca-3.0-numeric-grammar-1"
    max_modulus: int = 6
    test_budget: int = 4
    probe_min: int = 0
    probe_max: int = 12

    def validate(self) -> None:
        for name in ("task_id", "scope", "model_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        if type(self.max_modulus) is not int or self.max_modulus < 2:
            raise ValueError("max_modulus must be >= 2")
        if type(self.test_budget) is not int or self.test_budget < 0:
            raise ValueError("test_budget must be >= 0")
        if type(self.probe_min) is not int or type(self.probe_max) is not int:
            raise ValueError("probe bounds must be integers")
        if self.probe_max < self.probe_min:
            raise ValueError("probe_max must be >= probe_min")


@dataclass(frozen=True)
class LearningCycleReport:
    task_id: str
    scope: str
    hypothesis_language: str
    execution_provider: str
    raw_observation_ids: tuple[str, ...]
    structural_candidate_count: int
    induced_candidate_ids: tuple[str, ...]
    proposed_test_ids: tuple[str, ...]
    executed_test_ids: tuple[str, ...]
    remaining_test_budget: int
    candidate_statuses: tuple[tuple[str, str, int, int], ...]
    unresolved_candidate_ids: tuple[str, ...]
    limitations: tuple[str, ...]


def parse_numeric_observations(
    observations: Iterable[Observation],
) -> tuple[InputOutputExample, ...]:
    """Parse one 'integer<TAB>label' row per non-empty observation."""
    rows = []
    for observation in observations:
        observation.validate()
        parts = observation.content.split("\\t")
        if len(parts) != 2:
            raise ValueError("numeric training observation must be 'integer<TAB>label'")
        try:
            value = int(parts[0].strip())
        except ValueError as exc:
            raise ValueError("numeric input field must be an integer") from exc
        label = parts[1].strip()
        example = InputOutputExample(value, label)
        example.validate()
        rows.append(example)
    if not rows:
        raise ValueError("at least one raw training observation is required")
    return tuple(rows)


def run_learning_cycle(
    *,
    training_observations: Iterable[Observation],
    config: LearningCycleConfig,
    execute_environment: Callable[[int], str],
    execution_provider: str,
) -> tuple[CandidateRevisionLedger, LearningCycleReport]:
    """Run a finite induction/test/revision loop; no candidate is declared true."""
    config.validate()
    if not callable(execute_environment):
        raise ValueError("execute_environment must be callable")
    if not isinstance(execution_provider, str) or not execution_provider.strip():
        raise ValueError("execution_provider must be declared")
    observations = tuple(training_observations)
    examples = parse_numeric_observations(observations)
    if len({row.input_value for row in examples}) != len(examples):
        raise ValueError("training inputs must be unique")

    # This structural pass sees raw observations; its fragments are not meanings.
    structural = discover_candidates(
        observations,
        CandidateDiscoveryConfig(min_length=2, max_length=8, min_occurrences=2),
    )
    rules = induce_candidate_rules(examples, max_modulus=config.max_modulus)
    question_id = f"{config.task_id}:numeric-mapping"
    hypotheses = tuple(
        (rule.rule_id, rule) for rule in rules
    )
    proposals = derive_discriminating_proposals(
        rules,
        ((f"{config.task_id}:probe:{value}", value)
         for value in range(config.probe_min, config.probe_max + 1)
         if value not in {row.input_value for row in examples}),
        question_id=question_id,
    )
    ledger = CandidateRevisionLedger(
        CandidateSpec(rule.rule_id, config.model_version, config.scope)
        for rule in rules
    )
    executed = []
    used = set()
    # Rank all still-available proposals each iteration; deterministic tie-break.
    from nca.active_testing import rank_discriminating_tests
    while len(executed) < config.test_budget:
        ranked = rank_discriminating_tests(
            tuple(
                # Hypothesis is a lightweight declared representation of each rule.
                __import__("nca.hypotheses", fromlist=["Hypothesis"]).Hypothesis(
                    rule_id, question_id, f"{rule.family} rule {rule.parameters}",
                    rule.rule_id, config.scope,
                )
                for rule_id, rule in hypotheses
            ),
            proposals,
            used_test_ids=used,
        ) if len(rules) >= 2 else ()
        if not ranked:
            break
        test_id = ranked[0].test_id
        value = int(test_id.rsplit(":", 1)[1])
        observed = execute_environment(value)
        if not isinstance(observed, str) or not observed.strip():
            raise ValueError("environment must return a non-empty string outcome")
        result_observation = Observation.create(
            f"{test_id}:observation",
            f"input={value}\\toutput={observed}",
            execution_provider,
            "text",
        )
        for rule_id, rule in hypotheses:
            predicted = rule.predict(value)
            if predicted is None:
                raise ValueError("proposal included a rule with UNKNOWN prediction")
            ledger.append(CandidateRevisionEvent(
                event_id=f"{test_id}:{rule_id}:revision",
                candidate_id=rule_id,
                test_id=test_id,
                observation=result_observation,
                predicted_outcome=predicted,
                observed_outcome=observed,
            ))
        used.add(test_id)
        executed.append(test_id)

    statuses = tuple(
        (rule_id, ledger.current(rule_id).status,
         ledger.current(rule_id).support_count,
         ledger.current(rule_id).challenge_count)
        for rule_id, _ in hypotheses
    )
    report = LearningCycleReport(
        task_id=config.task_id,
        scope=config.scope,
        hypothesis_language="finite modulo and single-threshold integer-to-label rules",
        execution_provider=execution_provider,
        raw_observation_ids=tuple(item.observation_id for item in observations),
        structural_candidate_count=len(structural),
        induced_candidate_ids=tuple(rule_id for rule_id, _ in hypotheses),
        proposed_test_ids=tuple(item.test_id for item in proposals),
        executed_test_ids=tuple(executed),
        remaining_test_budget=config.test_budget - len(executed),
        candidate_statuses=statuses,
        unresolved_candidate_ids=tuple(rule_id for rule_id, _ in hypotheses),
        limitations=(
            "The grammar and parser are designer-specified and finite.",
            "The environment callback is external to NCA; its output is evidence, not ground truth.",
            "SUPPORTS/CHALLENGES are local prediction comparisons, not truth verification.",
            "No winner selection, probability learning, weight training, or open-domain language learning occurs.",
        ),
    )
    return ledger, report
