"""Reproducible controlled source-misbinding experiment for prototype 87."""
from __future__ import annotations

import json

from nca.attention import AttentionSelector, AttentionSignal
from nca.multi_episode_recall import EpisodeExperience, run_multi_episode_recall
from nca.source_attribution import evaluate_source_attribution, infer_source_attribution


def s(signal_id: str) -> AttentionSignal:
    return AttentionSignal(signal_id, "visual", 0.9, 0.9)


def run_experiment() -> dict:
    experiences = (
        EpisodeExperience(
            "episode-a", 1,
            (s("object:cup"), s("detail:blue"), s("place:kitchen"), s("time:morning")),
            ("place:kitchen", "time:morning"),
        ),
        EpisodeExperience(
            "episode-b", 2,
            (s("object:cup"), s("detail:red"), s("place:office"), s("time:evening")),
            ("place:office", "time:evening"),
        ),
    )
    result = run_multi_episode_recall(
        trial_id="prototype87-source-misbinding",
        experiences=experiences,
        target_event_id="episode-a",
        recall_tick=10,
        attention_selector=AttentionSelector(),
        attention_capacity=4.0,
        encoding_strength=0.9,
        cue_signature=("object:cup",),
        memory_decay_rate=0.0,
        candidate_limit=2,
        cue_strength=0.0,
    )
    # Context cues are current subjective retrieval cues, not target labels.
    cues = {
        "detail:blue": ("place:kitchen",),
        "detail:red": ("place:kitchen",),  # Deliberately misleading context.
        "object:cup": ("place:kitchen", "place:office"),
        "place:kitchen": ("place:kitchen",),
        "place:office": ("place:office",),
        "time:morning": ("time:morning",),
        "time:evening": ("time:morning",),  # A second controlled mismatch.
    }
    inferred = infer_source_attribution(result.report, cues, ambiguity_margin=0.01)
    return {
        "experiment": "NCA prototype 87 controlled source misbinding",
        "candidate_event_ids": list(result.report.candidate_event_ids),
        "recalled_content_ids": list(result.report.recalled_signal_ids),
        "attributions": [
            {
                "signal_id": row.signal_id,
                "actual_source_event_ids": list(row.actual_source_event_ids),
                "attributed_source_event_ids": list(row.attributed_source_event_ids),
                "context_scores": [
                    {"event_id": event_id, "score": score}
                    for event_id, score in row.context_scores
                ],
                "status": row.status.value,
                "origin_is_ambiguous": row.origin_is_ambiguous,
            }
            for row in inferred
        ],
        "external_metrics": evaluate_source_attribution(inferred),
        "content_evaluation": {
            "target_count": result.evaluation.target_count,
            "correct_count": result.evaluation.correct_count,
            "omission_count": result.evaluation.omission_count,
            "false_recall_count": result.evaluation.false_recall_count,
        },
        "interpretation_boundary": (
            "This isolates context-cue source attribution from content retrieval. "
            "The misleading context cue is an experimental manipulation, not a "
            "claim that the system spontaneously generates false memories. "
            "Actual source provenance remains unchanged and is scored externally."
        ),
    }


def main() -> None:
    print(json.dumps(run_experiment(), ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
