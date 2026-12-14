"""Reproduce mechanical transition-to-event identity behavior."""
from nca.mechanical_stimulus_events import MechanicalStimulusEventDetector


def main() -> None:
    detector = MechanicalStimulusEventDetector(
        source_namespace="demo-body", sectors=4
    )
    frames = (
        (0.0, 0.0, 0.0, 0.0),
        (0.5, 0.0, 0.0, 0.0),
        (0.5, 0.0, 0.0, 0.0),
        (0.8, 0.0, 0.3, 0.0),
        (0.0, 0.0, 0.0, 0.0),
    )
    for values in frames:
        events = detector.observe(values)
        print({
            "tick": detector.tick - 1,
            "sector_strains": values,
            "events": [
                {
                    "id": item.stimulus_event_id,
                    "sector": item.sector,
                    "kind": item.kind,
                    "delta": round(item.delta, 4),
                }
                for item in events
            ],
        })


if __name__ == "__main__":
    main()
