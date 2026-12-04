"""Resumable, checkpointed execution for the bounded numeric learning cycle.

Checkpoints are deterministic JSON-compatible snapshots. They preserve the
original observations, candidate ledger, consumed probes, task configuration,
and lifecycle state. Execution remains dependent on an explicitly supplied
environment callback after restore.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Callable, Iterable

from nca.active_testing import rank_discriminating_tests
from nca.candidate_revision import (
    CandidateRevisionEvent, CandidateRevisionLedger, CandidateSpec,
)
from nca.cognition import Observation
from nca.hypotheses import Hypothesis
from nca.induction import derive_discriminating_proposals, induce_candidate_rules
from nca.learning_cycle import LearningCycleConfig, parse_numeric_observations


@dataclass(frozen=True)
class LearningCycleCheckpoint:
    schema_version: int
    config: dict
    execution_provider: str
    training_observations: tuple[dict, ...]
    ledger: dict
    executed_test_ids: tuple[str, ...]
    status: str


class ResumableLearningCycle:
    """Bounded test executor with explicit pause/resume and replay validation."""

    STATUSES = frozenset({"ACTIVE", "PAUSED", "COMPLETED"})

    def __init__(
        self,
        *,
        training_observations: Iterable[Observation],
        config: LearningCycleConfig,
        execute_environment: Callable[[int], str],
        execution_provider: str,
    ) -> None:
        config.validate()
        if not callable(execute_environment):
            raise ValueError("execute_environment must be callable")
        if not isinstance(execution_provider, str) or not execution_provider.strip():
            raise ValueError("execution_provider must be declared")
        self.config = config
        self.execution_provider = execution_provider
        self.execute_environment = execute_environment
        self.training_observations = tuple(training_observations)
        examples = parse_numeric_observations(self.training_observations)
        if len({item.input_value for item in examples}) != len(examples):
            raise ValueError("training inputs must be unique")
        self.rules = induce_candidate_rules(examples, max_modulus=config.max_modulus)
        self.question_id = f"{config.task_id}:numeric-mapping"
        self.hypotheses = tuple(
            Hypothesis(
                rule.rule_id, self.question_id,
                f"{rule.family} rule {rule.parameters}", rule.rule_id, config.scope,
            )
            for rule in self.rules
        )
        known_inputs = {item.input_value for item in examples}
        self.proposals = derive_discriminating_proposals(
            self.rules,
            ((f"{config.task_id}:probe:{value}", value)
             for value in range(config.probe_min, config.probe_max + 1)
             if value not in known_inputs),
            question_id=self.question_id,
        )
        self.ledger = CandidateRevisionLedger(
            CandidateSpec(rule.rule_id, config.model_version, config.scope)
            for rule in self.rules
        )
        self.executed_test_ids: list[str] = []
        self.status = "ACTIVE"

    def run(self, max_new_tests: int | None = None) -> str:
        if self.status == "PAUSED":
            raise ValueError("paused cycle must be resumed before execution")
        if self.status == "COMPLETED":
            return self.status
        if max_new_tests is not None and (
            type(max_new_tests) is not int or max_new_tests < 0
        ):
            raise ValueError("max_new_tests must be a non-negative integer")
        allowance = self.config.test_budget - len(self.executed_test_ids)
        if max_new_tests is not None:
            allowance = min(allowance, max_new_tests)
        for _ in range(allowance):
            ranked = rank_discriminating_tests(
                self.hypotheses, self.proposals,
                used_test_ids=set(self.executed_test_ids),
            ) if len(self.rules) >= 2 else ()
            if not ranked:
                self.status = "COMPLETED"
                break
            test_id = ranked[0].test_id
            value = int(test_id.rsplit(":", 1)[1])
            observed = self.execute_environment(value)
            if not isinstance(observed, str) or not observed.strip():
                raise ValueError("environment must return a non-empty string outcome")
            result_observation = Observation.create(
                f"{test_id}:observation",
                f"input={value}\\toutput={observed}",
                self.execution_provider,
                "text",
            )
            # Validate all candidate predictions before mutating the ledger.
            events = []
            for rule in self.rules:
                predicted = rule.predict(value)
                if predicted is None:
                    raise ValueError("selected test has an UNKNOWN candidate prediction")
                events.append(CandidateRevisionEvent(
                    event_id=f"{test_id}:{rule.rule_id}:revision",
                    candidate_id=rule.rule_id,
                    test_id=test_id,
                    observation=result_observation,
                    predicted_outcome=predicted,
                    observed_outcome=observed,
                ))
            for event in events:
                self.ledger.append(event)
            self.executed_test_ids.append(test_id)
        if len(self.executed_test_ids) >= self.config.test_budget:
            self.status = "COMPLETED"
        else:
            remaining = rank_discriminating_tests(
                self.hypotheses, self.proposals,
                used_test_ids=set(self.executed_test_ids),
            ) if len(self.rules) >= 2 else ()
            if not remaining:
                self.status = "COMPLETED"
        return self.status

    def pause(self) -> None:
        if self.status != "ACTIVE":
            raise ValueError("only an active cycle can be paused")
        self.status = "PAUSED"

    def resume(self) -> None:
        if self.status != "PAUSED":
            raise ValueError("only a paused cycle can be resumed")
        self.status = "ACTIVE"

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "config": asdict(self.config),
            "execution_provider": self.execution_provider,
            "training_observations": [asdict(item) for item in self.training_observations],
            "ledger": self.ledger.snapshot(),
            "executed_test_ids": list(self.executed_test_ids),
            "status": self.status,
        }

    @classmethod
    def restore(
        cls, payload: dict, *, execute_environment: Callable[[int], str]
    ) -> "ResumableLearningCycle":
        expected = {
            "schema_version", "config", "execution_provider",
            "training_observations", "ledger", "executed_test_ids", "status",
        }
        if not isinstance(payload, dict) or set(payload) != expected:
            raise ValueError("invalid learning cycle checkpoint fields")
        if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
            raise ValueError("unsupported learning cycle checkpoint schema")
        if payload["status"] not in cls.STATUSES:
            raise ValueError("invalid learning cycle status")
        if not isinstance(payload["config"], dict) or set(payload["config"]) != {
            "task_id", "scope", "model_version", "max_modulus",
            "test_budget", "probe_min", "probe_max",
        }:
            raise ValueError("invalid learning cycle config")
        if not isinstance(payload["training_observations"], list):
            raise ValueError("training_observations must be a list")
        observations = []
        for row in payload["training_observations"]:
            if not isinstance(row, dict) or set(row) != {
                "observation_id", "content", "source_id", "modality", "content_sha256",
            }:
                raise ValueError("invalid checkpoint observation")
            observation = Observation(**row)
            observation.validate()
            observations.append(observation)
        if not isinstance(payload["executed_test_ids"], list) or any(
            not isinstance(item, str) for item in payload["executed_test_ids"]
        ):
            raise ValueError("invalid executed_test_ids")
        if len(set(payload["executed_test_ids"])) != len(payload["executed_test_ids"]):
            raise ValueError("executed_test_ids must be unique")
        config = LearningCycleConfig(**payload["config"])
        session = cls(
            training_observations=observations,
            config=config,
            execute_environment=execute_environment,
            execution_provider=payload["execution_provider"],
        )
        restored_ledger = CandidateRevisionLedger.restore(payload["ledger"])
        expected_candidates = session.ledger.snapshot()["candidates"]
        if restored_ledger.snapshot()["candidates"] != expected_candidates:
            raise ValueError("checkpoint candidate set does not match derived hypothesis set")
        executed = payload["executed_test_ids"]
        valid_test_ids = {item.test_id for item in session.proposals}
        if any(item not in valid_test_ids for item in executed):
            raise ValueError("checkpoint contains an unknown executed test")
        if len(executed) > config.test_budget:
            raise ValueError("checkpoint exceeds configured test budget")
        expected_event_count = len(executed) * len(session.rules)
        if len(restored_ledger.events) != expected_event_count:
            raise ValueError("checkpoint ledger event count does not match executed tests")
        event_test_ids = {event.test_id for event in restored_ledger.events}
        if event_test_ids != set(executed):
            raise ValueError("checkpoint executed tests and ledger events disagree")
        expected_event_ids = {
            f"{test_id}:{rule.rule_id}:revision"
            for test_id in executed for rule in session.rules
        }
        actual_event_ids = {event.event_id for event in restored_ledger.events}
        if actual_event_ids != expected_event_ids:
            raise ValueError("checkpoint does not contain exactly one revision per candidate and test")
        rules_by_id = {rule.rule_id: rule for rule in session.rules}
        for event in restored_ledger.events:
            if event.candidate_id not in rules_by_id:
                raise ValueError("checkpoint event references an unknown candidate")
            value = int(event.test_id.rsplit(":", 1)[1])
            rule = rules_by_id[event.candidate_id]
            if event.predicted_outcome != rule.predict(value):
                raise ValueError("checkpoint prediction does not match the declared hypothesis")
            if event.observation.observation_id != f"{event.test_id}:observation":
                raise ValueError("checkpoint test observation identity is inconsistent")
            expected_prefix = f"input={value}\\toutput="
            if not event.observation.content.startswith(expected_prefix):
                raise ValueError("checkpoint test observation content is inconsistent")
            if event.observation.source_id != payload["execution_provider"]:
                raise ValueError("checkpoint test observation provider is inconsistent")
        session.ledger = restored_ledger
        session.executed_test_ids = list(executed)
        session.status = payload["status"]
        if session.status == "COMPLETED" and len(executed) < config.test_budget:
            remaining = rank_discriminating_tests(
                session.hypotheses, session.proposals, used_test_ids=set(executed)
            ) if len(session.rules) >= 2 else ()
            if remaining:
                raise ValueError("completed checkpoint still has available tests")
        if session.status == "PAUSED" and len(executed) >= config.test_budget:
            raise ValueError("exhausted checkpoint cannot be paused")
        return session
