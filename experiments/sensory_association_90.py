"""Controlled experiment for attended sensory co-occurrence associations."""
import json
from nca.attention import AttentionResult, AttendedSignal
from nca.sensory_association import SensoryAssociationBuilder, SensoryFrame

def frame(frame_id, tick, attended, unattended=()):
    return SensoryFrame(frame_id, tick, AttentionResult(
        float(len(attended)), float(len(attended)),
        tuple(AttendedSignal(x, "visual", 0.8, 0.8, 1.0) for x in attended),
        tuple(unattended)))

def summarize(builder):
    return [{"pair": [x.left_signal_id, x.right_signal_id],
        "simultaneous_count": x.simultaneous_count, "temporal_count": x.temporal_count,
        "temporal_weight": round(x.temporal_weight, 6), "strength": round(x.strength, 6),
        "source_frame_ids": list(x.source_frame_ids)} for x in builder.associations]

def run_experiment():
    simultaneous = SensoryAssociationBuilder(repetition_gain=0.35)
    simultaneous.add_frame(frame("same-0", 0, ("texture:rough", "color:dark")))
    adjacent = SensoryAssociationBuilder(temporal_window=3, temporal_scale=2, repetition_gain=0.35)
    adjacent.extend((frame("near-0", 0, ("texture:rough",)), frame("near-1", 1, ("color:dark",))))
    repeated = SensoryAssociationBuilder(repetition_gain=0.35)
    repeated.extend((frame("repeat-0", 0, ("texture:rough", "color:dark")),
                     frame("repeat-1", 1, ("texture:rough", "color:dark")),
                     frame("repeat-2", 2, ("texture:rough", "color:dark"))))
    gated = SensoryAssociationBuilder()
    gated.add_frame(frame("gated-0", 0, ("texture:rough",), ("color:dark",)))
    return {"experiment": "NCA prototype 90 attended sensory association formation",
        "parameter_note": "Numeric settings are experimental controls, not physiological constants.",
        "scenarios": {"same_frame": summarize(simultaneous), "temporally_adjacent": summarize(adjacent),
            "repeated_cooccurrence": summarize(repeated), "unattended_signal_gated": summarize(gated)},
        "interpretation_boundary": ["Association is not causation, semantic similarity, or truth.",
            "Only attended signal IDs enter association formation.",
            "Temporal proximity is an experimental proxy, not a claim about neural timing."]}

if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2))
