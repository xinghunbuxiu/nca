"""Measure how a tissue-state stage changes receptor input dynamics."""
from nca.mechanical_stimulus_events import MechanicalStimulusEventDetector
from nca.receptor_adaptation import (
    AdaptationMode,
    AdaptationParameters,
    AdaptiveMechanoreceptor,
)
from nca.tissue_mechanics import SurfaceTissueMechanics, TissueMechanicalParameters


def make_receptor(mode):
    return AdaptiveMechanoreceptor(AdaptationParameters(
        mode=mode, adaptation_rate=0.3, adaptation_depth=0.8
    ))


def main():
    sequence = (0.0, 0.8, 0.8, 0.8, 0.0, 0.0)
    tissue = SurfaceTissueMechanics(
        TissueMechanicalParameters(sectors=2, response_rate=0.5)
    )
    raw_change = make_receptor(AdaptationMode.CHANGE_SENSITIVE)
    cascade_change = make_receptor(AdaptationMode.CHANGE_SENSITIVE)
    raw_sustained = make_receptor(AdaptationMode.SUSTAINED)
    cascade_sustained = make_receptor(AdaptationMode.SUSTAINED)
    external_events = MechanicalStimulusEventDetector(
        source_namespace="external", sectors=2
    )
    internal_events = MechanicalStimulusEventDetector(
        source_namespace="internal", sectors=2
    )

    rows = []
    for tick, external in enumerate(sequence):
        external_frame = (external, 0.0)
        tissue_frame = tissue.update(external_frame)
        internal = tissue_frame.internal_sector_strains[0]
        external_event_batch = external_events.observe(external_frame)
        internal_event_batch = internal_events.observe(tissue_frame.internal_sector_strains)
        rows.append({
            "tick": tick,
            "external": round(external, 6),
            "internal": round(internal, 6),
            "raw_change_response": round(raw_change.step(external).signal, 6),
            "cascade_change_response": round(cascade_change.step(internal).signal, 6),
            "raw_sustained_response": round(raw_sustained.step(external).signal, 6),
            "cascade_sustained_response": round(cascade_sustained.step(internal).signal, 6),
            "external_event_kinds": [event.kind for event in external_event_batch],
            "internal_transition_kinds": [event.kind for event in internal_event_batch],
        })

    print("All values are dimensionless; ticks are not milliseconds.")
    for row in rows:
        print(row)


if __name__ == "__main__":
    main()
