"""Endogenous current-context formation and source-attribution experiment."""
from __future__ import annotations
import json
from nca.attention import AttentionResult, AttendedSignal
from nca.context_formation import derive_current_context_cues
from nca.attention import AttentionSelector, AttentionSignal
from nca.multi_episode_recall import EpisodeExperience, run_multi_episode_recall
from nca.source_attribution import infer_source_attribution, evaluate_source_attribution


def sig(value):
    return AttentionSignal(value, "visual", 0.9, 0.9)


def frame(*ids):
    return AttentionResult(float(len(ids)), float(len(ids)),
        tuple(AttendedSignal(x, "visual", 0.9, 1.0) for x in ids), ())


def run_experiment():
    experiences = (
        EpisodeExperience("episode-a", 1,
            (sig("object:cup"), sig("detail:blue"), sig("place:kitchen")),
            ("place:kitchen",)),
        EpisodeExperience("episode-b", 2,
            (sig("object:cup"), sig("detail:red"), sig("place:office")),
            ("place:office",)),
    )
    recalled = run_multi_episode_recall(
        trial_id="prototype88-current-context", experiences=experiences,
        target_event_id="episode-a", recall_tick=10,
        attention_selector=AttentionSelector(), attention_capacity=3.0,
        encoding_strength=0.9, cue_signature=("object:cup",),
        memory_decay_rate=0.0, candidate_limit=2, cue_strength=0.0,
    ).report
    scenarios = {
        "matching_present_perception": {"detail:blue": frame("place:kitchen", "detail:blue")},
        "misleading_present_perception": {"detail:red": frame("place:kitchen", "detail:red")},
        "competing_present_perception": {"object:cup": frame(
            "place:kitchen", "place:office", "object:cup")},
    }
    rows = {}
    for name, frames in scenarios.items():
        cues = derive_current_context_cues(recalled, frames)
        attributions = infer_source_attribution(recalled, cues, ambiguity_margin=0.01)
        rows[name] = {
            "derived_context_cues": {k: list(v) for k, v in cues.items()},
            "attributions": [{
                "signal_id": x.signal_id,
                "actual_source_event_ids": list(x.actual_source_event_ids),
                "attributed_source_event_ids": list(x.attributed_source_event_ids),
                "status": x.status.value,
            } for x in attributions if x.signal_id in cues],
            "metrics": evaluate_source_attribution(
                x for x in attributions if x.signal_id in cues),
        }
    return {
        "experiment": "NCA prototype 88 current context formation",
        "candidate_event_ids": list(recalled.candidate_event_ids),
        "scenarios": rows,
        "boundary": (
            "Context cues are derived from attended current perceptual signals, "
            "not injected as attribution labels. The recalled item is excluded "
            "from its own context frame. Memory-derived context association, "
            "continuous perception, and semantic scene understanding are not implemented."
        ),
    }


def main():
    print(json.dumps(run_experiment(), ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
