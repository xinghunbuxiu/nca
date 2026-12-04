"""A small controlled environment with evaluator-held hidden rules.

The learner-facing method accepts only a declared test ID and returns an
observation/result. The hidden rule is retained by the environment object and
is never included in TestResult. This is an experiment boundary, NOT a
security boundary against arbitrary Python introspection or hostile code.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping

from nca.cognition import Observation
from nca.learning_episode import TestResult


class HiddenRuleEnvironment:
    def __init__(
        self,
        *,
        environment_id: str,
        hidden_rule: Callable[[int], str],
        test_inputs: Mapping[str, int],
    ) -> None:
        if not isinstance(environment_id, str) or not environment_id.strip():
            raise ValueError("environment_id must be non-empty")
        if not callable(hidden_rule):
            raise TypeError("hidden_rule must be callable")
        if not test_inputs:
            raise ValueError("at least one test input is required")
        normalized: dict[str, int] = {}
        for test_id, value in test_inputs.items():
            if not isinstance(test_id, str) or not test_id.strip():
                raise ValueError("test IDs must be non-empty strings")
            if type(value) is not int:
                raise ValueError("test inputs must be integers")
            normalized[test_id] = value
        self._environment_id = environment_id
        self._hidden_rule = hidden_rule
        self._test_inputs = normalized
        self._executed: set[str] = set()

    @property
    def executed_test_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._executed))

    def execute(self, test_id: str) -> TestResult:
        if test_id not in self._test_inputs:
            raise ValueError("unknown test_id")
        if test_id in self._executed:
            raise ValueError("test_id has already been executed")
        value = self._test_inputs[test_id]
        outcome = self._hidden_rule(value)
        if not isinstance(outcome, str) or not outcome.strip():
            raise ValueError("hidden rule must return a non-empty string")
        self._executed.add(test_id)
        observation = Observation.create(
            observation_id=f"{self._environment_id}:{test_id}",
            content=f"input={value}; observed_output={outcome}",
            source_id=self._environment_id,
            modality="controlled_environment",
        )
        return TestResult(test_id=test_id, observation=observation, outcome=outcome)
