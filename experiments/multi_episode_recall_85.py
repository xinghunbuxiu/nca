"""Reproducible result runner for the prototype 85 multi-episode recall experiment."""
from __future__ import annotations

import json

from nca.attention import AttentionSelector, AttentionSignal
from nca.multi_episode_recall import EpisodeExperience, run_multi_episode_recall


def _experience(event_id: str, tick: int, first: str, second: str, cue: str) -> EpisodeExperience:
    return EpisodeExperience(
        event_id=event_id,
        presentation_tick=tick,
        signals=(
            AttentionSignal(cue, "visual", 1.0, 1.0),
            AttentionSignal(first, "visual", 0.8, 0.8),
            AttentionSignal(second, "audio", 0.7, 0.7),
        ),
    )


def run_experiment() -> dict:
    experiences = (
        _experience("episode-a", 1, "detail-a1", "detail-a2", "place:park"),
        _experience("episode-b", 2, "detail-b1", "detail-b2", "place:park"),
        _experience("episode-c", 3, "detail-c1", "detail-c2", "place:station"),
    )
    results = []
    for candidate_limit in (1, 2):
        result = run_multi_episode_recall(
            trial_id=f"prototype85-capacity-{candidate_limit}",
            experiences=experiences,
            target_event_id="episode-a",
            recall_tick=10,
            attention_selector=AttentionSelector(),
            attention_capacity=3.0,
            encoding_strength=0.8,
            cue_signature=("place:park",),
            memory_decay_rate=0.0,
            candidate_limit=candidate_limit,
            cue_strength=0.0,
        )
        results.append({
            "candidate_limit": candidate_limit,
            "candidate_event_ids": list(result.report.candidate_event_ids),
            "recalled_signal_ids": list(result.report.recalled_signal_ids),
            "evidence": [
                {
                    "signal_id": item.signal_id,
                    "support_score": item.support_score,
                    "source_event_ids": list(item.source_event_ids),
                }
                for item in result.report.evidence
            ],
            "target_count": result.evaluation.target_count,
            "recalled_count": result.evaluation.recalled_count,
            "correct_count": result.evaluation.correct_count,
            "omission_count": result.evaluation.omission_count,
            "false_recall_count": result.evaluation.false_recall_count,
            "target_recall_rate": result.evaluation.target_recall_rate,
            "recall_precision": result.evaluation.recall_precision,
        })
    return {
        "experiment": "NCA prototype 85 multi-episode recall competition",
        "protocol": "three sequential episodes; shared cue for two; one unrelated; fixed target episode",
        "attention_capacity_per_episode": 3.0,
        "encoding_strength": 0.8,
        "recall_tick": 10,
        "cue_signature": ["place:park"],
        "target_event_id_experimenter_only": "episode-a",
        "results": results,
        "interpretation_boundary": (
            "Deterministic mechanism test. Non-target details are real memories from "
            "another episode, not fabricated items; their inclusion is an error only "
            "relative to the experimenter's target-episode question."
        ),
    }


def main() -> None:
    print(json.dumps(run_experiment(), ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
