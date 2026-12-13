"""Adversarial evaluation of dependence-aware qualitative evidence aggregation.

Scenario labels are evaluator-side only. The aggregator receives evidence records
and explicit provenance groups; it never receives the scenario's expected answer.
"""
from __future__ import annotations

from dataclasses import dataclass

from nca.evidence_assessment import (
    ClaimEvidence,
    EvidenceAggregator,
    EvidenceKind,
    EvidencePolarity,
    EvidenceStatus,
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
        return sum(
            item.actual_status in (EvidenceStatus.SUPPORTED, EvidenceStatus.REFUTED)
            for item in self.repeated_relay_cases
        )


def _evaluate(
    scenario_id: str,
    rows: tuple[tuple[str, str, str, EvidenceKind, EvidencePolarity], ...],
    expected: EvidenceStatus,
) -> EvidenceScenarioResult:
    aggregator = EvidenceAggregator(minimum_independent_groups=2)
    for evidence_id, source_id, group_id, kind, polarity in rows:
        aggregator.observe(ClaimEvidence(
            evidence_id=evidence_id,
            claim_id=f"claim:{scenario_id}",
            source_id=source_id,
            dependence_group=group_id,
            kind=kind,
            polarity=polarity,
        ))
    assessment = aggregator.assess(f"claim:{scenario_id}")
    return EvidenceScenarioResult(
        scenario_id=scenario_id,
        expected_status=expected,
        actual_status=assessment.status,
        evidence_count=len(rows),
        dependence_group_count=len({row[2] for row in rows}),
        correct=assessment.status == expected,
    )


def _relay_rows(count: int, *, preserve_origin_group: bool) -> tuple[
    tuple[str, str, str, EvidenceKind, EvidencePolarity], ...
]:
    return tuple(
        (
            f"relay-{count}-{index}",
            f"relay-source-{index}",
            "same-original-gesture" if preserve_origin_group else f"incorrect-new-group-{index}",
            EvidenceKind.COMMUNICATION,
            EvidencePolarity.SUPPORTS,
        )
        for index in range(count)
    )


def run_evidence_adversarial_evaluation() -> EvidenceAdversarialReport:
    """Run fixed adversarial cases; expected labels are not passed to the aggregator."""
    direct = EvidenceKind.DIRECT_PERCEPTION
    gesture = EvidenceKind.GESTURE
    support = EvidencePolarity.SUPPORTS
    refute = EvidencePolarity.REFUTES

    scenarios = (
        _evaluate("relay-1", _relay_rows(1, preserve_origin_group=True), EvidenceStatus.INSUFFICIENT),
        _evaluate("relay-10", _relay_rows(10, preserve_origin_group=True), EvidenceStatus.INSUFFICIENT),
        _evaluate("relay-100", _relay_rows(100, preserve_origin_group=True), EvidenceStatus.INSUFFICIENT),
        _evaluate("provenance-split-error", _relay_rows(10, preserve_origin_group=False), EvidenceStatus.SUPPORTED),
        _evaluate("gesture-refuted-by-direct", (
            ("gesture", "person-A", "gesture-origin", gesture, support),
            ("direct-refutation", "self", "later-direct-1", direct, refute),
        ), EvidenceStatus.CONFLICTED),
        _evaluate("independent-direct-support", (
            ("direct-1", "self-observer-1", "observation-1", direct, support),
            ("direct-2", "self-observer-2", "observation-2", direct, support),
        ), EvidenceStatus.SUPPORTED),
        _evaluate("independent-direct-refutation", (
            ("direct-1", "self-observer-1", "observation-1", direct, refute),
            ("direct-2", "self-observer-2", "observation-2", direct, refute),
        ), EvidenceStatus.REFUTED),
        _evaluate("conflicting-direct-observations", (
            ("direct-1", "self-observer-1", "observation-1", direct, support),
            ("direct-2", "self-observer-2", "observation-2", direct, refute),
        ), EvidenceStatus.CONFLICTED),
        _evaluate("single-direct-observation", (
            ("direct-1", "self-observer-1", "observation-1", direct, support),
        ), EvidenceStatus.INSUFFICIENT),
    )
    return EvidenceAdversarialReport(scenarios)
