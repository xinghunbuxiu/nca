"""Prototype 113: audit the mapping between cognitive ticks and ledger prefixes."""
from __future__ import annotations

import json

from nca.episode_memory import EpisodeEventType, EpisodeLedger
from nca.learning_understanding import LearningUnderstandingSystem


def replay_prefix(system: LearningUnderstandingSystem, count: int) -> EpisodeLedger:
    document = json.loads(system.ledger.to_json())
    if not isinstance(count, int) or isinstance(count, bool) or not 0 <= count <= len(document["events"]):
        raise ValueError("count must identify a valid ledger prefix")
    document["events"] = document["events"][:count]
    return EpisodeLedger.from_json(json.dumps(document, ensure_ascii=False))


def derived_tick_by_event(ledger: EpisodeLedger) -> dict[str, int]:
    """Derive a piecewise-constant tick coordinate from ledger order; not stored metadata."""
    tick = 0
    result = {}
    for event in ledger.events:
        if event.event_type is EpisodeEventType.COGNITIVE_TIME_ADVANCED:
            tick = event.payload["tick"]
        result[event.event_id] = tick
    return result


def run_experiment() -> dict:
    system = LearningUnderstandingSystem(individual_id="prototype-113")
    system.learning.learn("猫属于动物。", source_id="source-cat")
    tick_zero_after_cat = len(system.ledger.events)
    system.learning.learn("狗属于动物。", source_id="source-dog")
    tick_zero_after_dog = len(system.ledger.events)

    first_advance = system.cognitive_time.advance(1)
    tick_one_after_advance = len(system.ledger.events)
    system.learning.learn("鸟属于动物。", source_id="source-bird")
    tick_one_after_bird = len(system.ledger.events)

    checkpoints = {
        "tick_0_after_cat": tick_zero_after_cat,
        "tick_0_after_dog": tick_zero_after_dog,
        "tick_1_after_advance": tick_one_after_advance,
        "tick_1_after_bird": tick_one_after_bird,
    }
    views = {}
    for label, count in checkpoints.items():
        ledger = replay_prefix(system, count)
        model = LearningUnderstandingSystem(ledger, individual_id=system.individual_id)
        views[label] = {
            "tick": model.cognitive_time.current_tick,
            "facts": sorted(f"{f.subject}:{f.relation}:{f.object}" for f in model.knowledge.facts),
            "event_count": len(ledger.events),
        }

    return {
        "checkpoints": views,
        "derived_event_ticks": derived_tick_by_event(system.ledger),
        "first_advance_event_id": first_advance.event_id,
        "same_tick_zero_has_distinct_prefixes": (
            tick_zero_after_cat != tick_zero_after_dog
            and views["tick_0_after_cat"]["tick"] == views["tick_0_after_dog"]["tick"]
            and views["tick_0_after_cat"]["facts"] != views["tick_0_after_dog"]["facts"]
        ),
        "same_tick_one_has_distinct_prefixes": (
            tick_one_after_advance != tick_one_after_bird
            and views["tick_1_after_advance"]["tick"] == views["tick_1_after_bird"]["tick"]
            and views["tick_1_after_advance"]["facts"] != views["tick_1_after_bird"]["facts"]
        ),
        "interpretation": (
            "A cognitive tick identifies a time coordinate, not a unique ledger prefix. "
            "The latest prefix at a tick is only defined relative to a chosen cutoff."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True))
