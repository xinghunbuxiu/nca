"""Controlled one-factor-at-a-time delayed-recall parameter sweep."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Iterable

from nca.attention import AttentionSelector, AttentionSignal
from nca.delayed_recall_experiment import run_delayed_recall_trial


@dataclass(frozen=True)
class SweepCondition:
    factor: str
    level: float
    attention_capacity: float
    encoding_strength: float
    delay_ticks: int
    cue_strength: float


@dataclass(frozen=True)
class SweepRow:
    condition: SweepCondition
    target_count: int
    recalled_count: int
    correct_count: int
    omission_count: int
    false_recall_count: int
    target_recall_rate: float
    recall_precision: float
    recalled_signal_ids: tuple[str, ...]


def controlled_conditions() -> tuple[SweepCondition, ...]:
    """Four independent three-level sweeps around one declared baseline."""
    baseline = {
        "attention_capacity": 4.0,
        "encoding_strength": 0.8,
        "delay_ticks": 10,
        "cue_strength": 0.5,
    }
    definitions = (
        ("attention_capacity", (1.0, 2.0, 4.0)),
        ("encoding_strength", (0.25, 0.5, 0.8)),
        ("delay_ticks", (0, 10, 50)),
        ("cue_strength", (0.0, 0.5, 1.0)),
    )
    rows = []
    for factor, levels in definitions:
        for level in levels:
            values = dict(baseline)
            values[factor] = level
            rows.append(SweepCondition(
                factor=factor,
                level=float(level),
                attention_capacity=float(values["attention_capacity"]),
                encoding_strength=float(values["encoding_strength"]),
                delay_ticks=int(values["delay_ticks"]),
                cue_strength=float(values["cue_strength"]),
            ))
    return tuple(rows)


def run_controlled_sweep(
    conditions: Iterable[SweepCondition] | None = None,
) -> tuple[SweepRow, ...]:
    """Run 12 deterministic trials; only one factor changes within each group."""
    selected_conditions = tuple(controlled_conditions() if conditions is None else conditions)
    signals = (
        AttentionSignal("signal-a", "visual", 1.0, 1.0),
        AttentionSignal("signal-b", "visual", 0.8, 0.8),
        AttentionSignal("signal-c", "audio", 0.6, 0.6),
        AttentionSignal("signal-d", "touch", 0.4, 0.4),
    )
    targets = tuple(item.signal_id for item in signals)
    rows = []
    for index, condition in enumerate(selected_conditions):
        if not isinstance(condition, SweepCondition):
            raise TypeError("conditions must contain SweepCondition values")
        result = run_delayed_recall_trial(
            trial_id=f"prototype84-{condition.factor}-{index}",
            signals=signals,
            target_signal_ids=targets,
            presentation_tick=0,
            recall_tick=condition.delay_ticks,
            attention_selector=AttentionSelector(),
            attention_capacity=condition.attention_capacity,
            encoding_strength=condition.encoding_strength,
            cue_signature=("signal-a",),
            memory_decay_rate=0.02,
            candidate_limit=1,
            minimum_candidate_score=0.05,
            minimum_item_score=0.05,
            cue_strength=condition.cue_strength,
        )
        evaluation = result.evaluation
        rows.append(SweepRow(
            condition=condition,
            target_count=evaluation.target_count,
            recalled_count=evaluation.recalled_count,
            correct_count=evaluation.correct_count,
            omission_count=evaluation.omission_count,
            false_recall_count=evaluation.false_recall_count,
            target_recall_rate=evaluation.target_recall_rate,
            recall_precision=evaluation.recall_precision,
            recalled_signal_ids=result.report.recalled_signal_ids,
        ))
    return tuple(rows)


def result_document(rows: Iterable[SweepRow]) -> dict:
    """Serialize explicit per-trial denominators and condition parameters."""
    records = []
    for row in rows:
        records.append({
            "condition": asdict(row.condition),
            "target_count": row.target_count,
            "recalled_count": row.recalled_count,
            "correct_count": row.correct_count,
            "omission_count": row.omission_count,
            "false_recall_count": row.false_recall_count,
            "target_recall_rate": row.target_recall_rate,
            "recall_precision": row.recall_precision,
            "recalled_signal_ids": list(row.recalled_signal_ids),
        })
    return {
        "experiment": "NCA prototype 84 controlled delayed-recall sweep",
        "protocol": "one-factor-at-a-time; fixed four-signal stimulus; deterministic",
        "trial_count": len(records),
        "denominator_definitions": {
            "target_recall_rate": "correct_count / target_count",
            "recall_precision": "correct_count / recalled_count",
            "omission_count": "target items not reported",
            "false_recall_count": "reported non-target items",
        },
        "rows": records,
    }


def main() -> None:
    print(json.dumps(result_document(run_controlled_sweep()), ensure_ascii=False,
                     sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
