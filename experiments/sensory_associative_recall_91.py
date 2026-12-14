"""Controlled experiment: current attended perception activates sensory-linked memories."""
import json
from nca.attention import AttentionResult, AttendedSignal
from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility
from nca.sensory_association import SensoryAssociation
from nca.sensory_associative_recall import retrieve_memories_from_current_perception


def run_experiment():
    ledger = EpisodeLedger()
    memory = MemoryAccessibility(ledger, decay_rate=0.0)
    for index, (event_id, cues) in enumerate((
        ("past-rain", ("color:dark", "sound:low", "body:cool")),
        ("past-lamp", ("color:bright", "heat:warm")),
    )):
        ledger.append(event_id=event_id, event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION, payload={"features": list(cues)})
        memory.encode(event_id, cue_signature=cues, tick=index, encoding_strength=0.9)
    current = AttentionResult(1.0, 1.0,
        (AttendedSignal("texture:rough", "touch", 0.9, 1.0),), ())
    links = (
        SensoryAssociation("texture:rough", "color:dark", 1, 0, 0.0, 0.85, ("frame-rough-dark",)),
        SensoryAssociation("color:dark", "sound:low", 1, 0, 0.0, 0.75, ("frame-dark-low",)),
        SensoryAssociation("texture:rough", "color:bright", 1, 0, 0.0, 0.2, ("frame-rough-bright",)),
    )
    result = retrieve_memories_from_current_perception(
        current, links, memory, tick=10, max_hops=2,
        spread_factor=0.8, minimum_activation=0.1, candidate_limit=5)
    return {
        "experiment": "NCA prototype 91 perception-triggered associative memory retrieval",
        "current_perception": list(result.current_perceptual_signal_ids),
        "activated_associative_cues": list(result.activated_associative_cues),
        "memory_candidates": [{
            "event_id": item.event_id,
            "retrieval_score": round(item.retrieval_score, 6),
            "current_perceptual_cues": list(item.current_perceptual_cues),
            "associative_memory_cues": list(item.associative_memory_cues),
            "sensory_association_frame_ids": list(item.sensory_association_frame_ids),
        } for item in result.candidates],
        "interpretation_boundary": [
            "A retrieved episode is a memory candidate, not a current percept.",
            "Associative activation is not proof that remembered content is true now.",
            "All associations retain source frame IDs; memory candidates retain event IDs.",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2))
