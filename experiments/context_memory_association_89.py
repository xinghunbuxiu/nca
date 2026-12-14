"""Experiment: current perception activates independent associative memories."""
from __future__ import annotations
import json

from nca.attention import AttentionResult, AttendedSignal, AttentionSelector, AttentionSignal
from nca.context_memory_association import derive_context_from_perception_and_memory
from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility
from nca.multi_episode_recall import EpisodeExperience, run_multi_episode_recall
from nca.source_attribution import evaluate_source_attribution, infer_source_attribution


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
    report = run_multi_episode_recall(
        trial_id="prototype89-associative-context", experiences=experiences,
        target_event_id="episode-a", recall_tick=10,
        attention_selector=AttentionSelector(), attention_capacity=3.0,
        encoding_strength=0.9, cue_signature=("object:cup",),
        memory_decay_rate=0.0, candidate_limit=2, cue_strength=0.0,
    ).report

    ledger = EpisodeLedger()
    memory = MemoryAccessibility(ledger, decay_rate=0.0)
    independent = {
        "ambient-kitchen": ("percept:woodgrain", "place:kitchen", "ambient:windowlight"),
        "ambient-office": ("percept:metal", "place:office", "ambient:fluorescent"),
    }
    for index, (event_id, cues) in enumerate(independent.items()):
        ledger.append(event_id=event_id, event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"context_signal_ids": list(cues)})
        memory.encode(event_id, cue_signature=cues, tick=index, encoding_strength=0.9)

    scenarios = {
        "perception_activates_kitchen_memory": {
            "detail:blue": frame("percept:woodgrain", "detail:blue")},
        "perception_activates_office_memory": {
            "detail:red": frame("percept:metal", "detail:red")},
        "misleading_association_biases_source": {
            "detail:red": frame("percept:woodgrain", "detail:red")},
        "competing_associations": {
            "object:cup": frame("percept:woodgrain", "percept:metal", "object:cup")},
    }
    output = {}
    for name, frames in scenarios.items():
        contexts = derive_context_from_perception_and_memory(
            report, frames, memory, tick=10)
        context_map = {x.signal_id: x.combined_cues for x in contexts}
        attributions = infer_source_attribution(report, context_map, ambiguity_margin=0.01)
        selected = [x for x in attributions if x.signal_id in frames]
        output[name] = {
            "context_channels": [{
                "signal_id": x.signal_id,
                "perceptual_cues": list(x.perceptual_cues),
                "associative_memory_cues": list(x.associative_memory_cues),
                "associative_memory_event_ids": list(x.associative_memory_event_ids),
            } for x in contexts if x.signal_id in frames],
            "attributions": [{
                "signal_id": x.signal_id,
                "actual_source_event_ids": list(x.actual_source_event_ids),
                "attributed_source_event_ids": list(x.attributed_source_event_ids),
                "status": x.status.value,
            } for x in selected],
            "metrics": evaluate_source_attribution(selected),
        }
    return {
        "experiment": "NCA prototype 89 perception and independent associative memory",
        "candidate_event_ids": list(report.candidate_event_ids),
        "scenarios": output,
        "boundary": (
            "Independent ambient traces are synthetic controlled inputs. The "
            "mechanism uses co-occurrence activation, not semantic understanding. "
            "Recall candidates and association paths through them are excluded "
            "from context evidence; actual source bindings are not read."
        ),
    }


def main():
    print(json.dumps(run_experiment(), ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
