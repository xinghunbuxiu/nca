"""Adversarial evaluation of event-origin-aware evidence aggregation."""
from __future__ import annotations

from dataclasses import dataclass

from nca.evidence_assessment import (
    ClaimEvidence, EvidenceAggregator, EvidenceKind, EvidencePolarity, EvidenceStatus,
)


@dataclass(frozen=True)
class EvidenceScenarioResult:
    scenario_id: str
    expected_status: EvidenceStatus
    actual_status: EvidenceStatus
    evidence_count: int
    dependence_group_count: int
    correct: bool


@dataclass(frozen=True)
class EvidenceAdversarialReport:
    scenarios: tuple[EvidenceScenarioResult, ...]

    @property
    def scenario_count(self) -> int:
        return len(self.scenarios)

    @property
    def correct_count(self) -> int:
        return sum(item.correct for item in self.scenarios)

    @property
    def accuracy(self) -> float:
        return self.correct_count / self.scenario_count if self.scenario_count else 0.0

    @property
    def repeated_relay_cases(self) -> tuple[EvidenceScenarioResult, ...]:
        return tuple(item for item in self.scenarios if item.scenario_id.startswith("relay-"))

    @property
    def repeated_relay_amplification_count(self) -> int:
        return sum(item.actual_status in (EvidenceStatus.SUPPORTED, EvidenceStatus.REFUTED)
                   for item in self.repeated_relay_cases)


def _evaluate(scenario_id, rows, expected):
    aggregator = EvidenceAggregator(minimum_independent_groups=2)
    for evidence_id, source_id, origins, kind, polarity in rows:
        aggregator.observe(ClaimEvidence(evidence_id, f"claim:{scenario_id}", source_id,
                                         origins, kind, polarity))
    assessment = aggregator.assess(f"claim:{scenario_id}")
    groups = {origin for row in rows for origin in row[2]}
    return EvidenceScenarioResult(scenario_id, expected, assessment.status, len(rows),
                                  len(groups), assessment.status == expected)


def _relay_rows(count, *, same_origin=True):
    return tuple((f"relay-{count}-{i}", f"relay-source-{i}",
                  ("original-gesture",) if same_origin else (f"fake-origin-{i}",),
                  EvidenceKind.COMMUNICATION, EvidencePolarity.SUPPORTS)
                 for i in range(count))


def run_evidence_adversarial_evaluation():
    direct, gesture = EvidenceKind.DIRECT_PERCEPTION, EvidenceKind.GESTURE
    support, refute = EvidencePolarity.SUPPORTS, EvidencePolarity.REFUTES
    scenarios = (
        _evaluate("relay-1", _relay_rows(1), EvidenceStatus.INSUFFICIENT),
        _evaluate("relay-10", _relay_rows(10), EvidenceStatus.INSUFFICIENT),
        _evaluate("relay-100", _relay_rows(100), EvidenceStatus.INSUFFICIENT),
        _evaluate("formerly-split-provenance", _relay_rows(10, same_origin=True), EvidenceStatus.INSUFFICIENT),
        _evaluate("gesture-refuted-by-direct", (
            ("gesture", "person-A", ("gesture-event",), gesture, support),
            ("direct-refutation", "self", ("later-perception",), direct, refute),
        ), EvidenceStatus.CONFLICTED),
        _evaluate("independent-direct-support", (
            ("direct-1", "self-1", ("observation-1",), direct, support),
            ("direct-2", "self-2", ("observation-2",), direct, support),
        ), EvidenceStatus.SUPPORTED),
        _evaluate("independent-direct-refutation", (
            ("direct-1", "self-1", ("observation-1",), direct, refute),
            ("direct-2", "self-2", ("observation-2",), direct, refute),
        ), EvidenceStatus.REFUTED),
        _evaluate("conflicting-direct-observations", (
            ("direct-1", "self-1", ("observation-1",), direct, support),
            ("direct-2", "self-2", ("observation-2",), direct, refute),
        ), EvidenceStatus.CONFLICTED),
        _evaluate("single-direct-observation", (
            ("direct-1", "self-1", ("observation-1",), direct, support),
        ), EvidenceStatus.INSUFFICIENT),
        _evaluate("overlapping-origin-sets", (
            ("e1", "relay-A", ("origin-A", "origin-B"), EvidenceKind.COMMUNICATION, support),
            ("e2", "relay-B", ("origin-B", "origin-C"), EvidenceKind.COMMUNICATION, support),
        ), EvidenceStatus.INSUFFICIENT),
        _evaluate("unknown-provenance", (
            ("e1", "relay-A", (), EvidenceKind.COMMUNICATION, support),
            ("e2", "relay-B", (), EvidenceKind.COMMUNICATION, support),
        ), EvidenceStatus.INSUFFICIENT),
    )
    return EvidenceAdversarialReport(scenarios)
