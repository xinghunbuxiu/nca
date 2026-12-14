"""Reproducible source/context attribution experiment for prototype 86."""
from __future__ import annotations

import json

from nca.attention import AttentionSelector, AttentionSignal
from nca.multi_episode_recall import EpisodeExperience, run_multi_episode_recall


def s(signal_id: str) -> AttentionSignal:
    return AttentionSignal(signal_id, "visual", 0.9, 0.9)


def run_experiment() -> dict:
    experiences = (
        EpisodeExperience(
            "episode-a", 1,
            (s("object:cup"), s("detail:blue"), s("detail:scratch"),
             s("place:kitchen"), s("time:morning")),
            ("place:kitchen", "time:morning"),
        ),
        EpisodeExperience(
            "episode-b", 2,
            (s("object:cup"), s("detail:red"), s("detail:scratch"),
             s("place:office"), s("time:evening")),
            ("place:office", "time:evening"),
        ),
    )
    result = run_multi_episode_recall(
        trial_id="prototype86-source-context",
        experiences=experiences,
        target_event_id="episode-a",
        recall_tick=10,
        attention_selector=AttentionSelector(),
        attention_capacity=5.0,
        encoding_strength=0.9,
        cue_signature=("object:cup",),
        memory_decay_rate=0.0,
        candidate_limit=2,
        cue_strength=0.0,
    )
    return {
        "experiment": "NCA prototype 86 source attribution and context binding",
        "candidate_event_ids": list(result.report.candidate_event_ids),
        "items": [
            {
                "signal_id": item.signal_id,
                "source_event_ids": list(item.source_event_ids),
                "attribution_status": item.attribution_status,
                "source_bindings": [
                    {
                        "event_id": binding.event_id,
                        "context_signal_ids": list(binding.context_signal_ids),
                    }
                    for binding in item.source_bindings
                ],
            }
            for item in result.report.evidence
        ],
        "evaluation": {
            "target_count": result.evaluation.target_count,
            "correct_count": result.evaluation.correct_count,
            "omission_count": result.evaluation.omission_count,
            "false_recall_count": result.evaluation.false_recall_count,
        },
        "interpretation_boundary": (
            "Context is an explicitly supplied set of attended signal IDs, not an "
            "automatically understood semantic scene. Multiple source episodes are "
            "marked ambiguous; this is a provenance mechanism test, not a human study."
        ),
    }


def main() -> None:
    print(json.dumps(run_experiment(), ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
