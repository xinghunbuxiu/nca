import json
from math import atan2, pi

from nca.active_exploration import MotorCommand
from nca.attention import AttentionSelector
from nca.body_signal_integration import BodySignalIntegrator
from nca.cellular_touch_adaptation import AdaptiveCellularTouchSensor
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject
from nca.episode_memory import EpisodeLedger
from nca.memory_accessibility import MemoryAccessibility
from nca.sensory_attention import encode_sensory_frame
from nca.sensory_signal_bridge import touch_signals


def run_competition(capacity: float) -> dict:
    world = EmbodiedWorld((
        PhysicalObject("world-left", (0.4, 0.0), 0.25, 0.9, 0.7),
        PhysicalObject("world-upper", (0.0, 0.4), 0.25, 0.9, 0.7),
    ))
    body = Body(position=(0.0, 0.0))
    step = world.execute(body, MotorCommand("two-point-contact", (0.0, 0.0), 0.8))
    sensor = AdaptiveCellularTouchSensor(sectors=8)
    transduced = sensor.read(step.perceptions)
    field = BodySignalIntegrator(sectors=8).integrate(transduced)
    signals = touch_signals(transduced, sectors=8)
    ledger = EpisodeLedger(origin_namespace="competition-98")
    memory = MemoryAccessibility(ledger)
    encoded = encode_sensory_frame(
        frame_id=f"two-contact-capacity-{capacity:g}", signals=signals,
        selector=AttentionSelector(), attention_capacity=capacity,
        ledger=ledger, memory=memory, encoding_strength=0.8,
    )
    sector_by_location = {}
    for item in signals:
        angle = atan2(item.location[1], item.location[0]) % (2.0 * pi)
        sector_by_location[item.location] = int(angle / (2.0 * pi / 8))
    attended_ids = [item.signal_id for item in encoded.attention.attended]
    attended_sectors = sorted({
        sector_by_location[tuple(json.loads(signal_id.split(":", 1)[1])[2])]
        for signal_id in attended_ids
    })
    return {
        "capacity": capacity,
        "world_contacts": step.contact_count,
        "active_body_sectors": next(s.active_sector_count for s in field.summaries
                                    if s.mode.value == "change_sensitive"),
        "attended_channel_count": len(attended_ids),
        "attended_sectors": attended_sectors,
        "unattended_channel_count": len(encoded.attention.unattended_signal_ids),
        "memory_cue_count": len(encoded.memory_trace.cue_signature) if encoded.memory_trace else 0,
    }


def main() -> None:
    print(json.dumps([run_competition(value) for value in (0.0, 1.0, 2.0, 4.0)],
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
