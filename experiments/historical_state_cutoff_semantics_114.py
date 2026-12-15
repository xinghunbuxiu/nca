"""Prototype 114: define explicit historical cutoff semantics without a production API."""
from __future__ import annotations

import json

from nca.episode_memory import EpisodeEventType, EpisodeLedger
from nca.learning_understanding import LearningUnderstandingSystem


class UnclosedTickError(ValueError):
    """Raised when a tick has no later advance event proving its end."""


def replay_prefix(system: LearningUnderstandingSystem, event_count: int) -> EpisodeLedger:
    document = json.loads(system.ledger.to_json())
    if (not isinstance(event_count, int) or isinstance(event_count, bool)
            or not 0 <= event_count <= len(document["events"])):
        raise ValueError("event_count must identify a valid ledger prefix")
    document["events"] = document["events"][:event_count]
    return EpisodeLedger.from_json(json.dumps(document, ensure_ascii=False))


def resolve_at_event(system: LearningUnderstandingSystem, event_id: str) -> dict:
    for index, event in enumerate(system.ledger.events):
        if event.event_id == event_id:
            return {"mode": "AT_EVENT", "event_id": event_id,
                    "event_count": index + 1, "closed": True}
    raise KeyError(event_id)


def resolve_tick_start(system: LearningUnderstandingSystem, tick: int) -> dict:
    if not isinstance(tick, int) or isinstance(tick, bool) or tick < 0:
        raise ValueError("tick must be a non-negative integer")
    if tick == 0:
        return {"mode": "AT_TICK_START", "tick": 0,
                "event_count": 0, "closed": True}
    for index, event in enumerate(system.ledger.events):
        if (event.event_type is EpisodeEventType.COGNITIVE_TIME_ADVANCED
                and event.payload.get("tick") == tick):
            return {"mode": "AT_TICK_START", "tick": tick,
                    "event_count": index + 1, "closed": True}
    raise ValueError(f"tick {tick} has no explicit entry boundary in this ledger")


def resolve_tick_end(system: LearningUnderstandingSystem, tick: int) -> dict:
    if not isinstance(tick, int) or isinstance(tick, bool) or tick < 0:
        raise ValueError("tick must be a non-negative integer")
    entered = tick == 0
    for index, event in enumerate(system.ledger.events):
        if event.event_type is not EpisodeEventType.COGNITIVE_TIME_ADVANCED:
            continue
        event_tick = event.payload["tick"]
        if event_tick == tick:
            entered = True
        elif event_tick > tick and entered:
            return {"mode": "AT_TICK_END", "tick": tick,
                    "event_count": index, "closed": True,
                    "closing_event_id": event.event_id}
    if not entered:
        raise ValueError(f"tick {tick} has no observed entry boundary")
    raise UnclosedTickError(
        f"tick {tick} has no later advance event; current ledger tail is open, not a proven tick end"
    )


def view_at(system: LearningUnderstandingSystem, cutoff: dict) -> LearningUnderstandingSystem:
    ledger = replay_prefix(system, cutoff["event_count"])
    return LearningUnderstandingSystem(ledger, individual_id=system.individual_id)


def run_experiment() -> dict:
    system = LearningUnderstandingSystem(individual_id="prototype-114")
    cat = system.learning.learn("猫属于动物。", source_id="source-cat")
    dog = system.learning.learn("狗属于动物。", source_id="source-dog")
    tick_zero_after_dog = len(system.ledger.events)
    system.cognitive_time.advance(2)
    tick_two_start = resolve_tick_start(system, 2)
    bird = system.learning.learn("鸟属于动物。", source_id="source-bird")
    tick_two_open_tail_count = len(system.ledger.events)
    system.cognitive_time.advance(3)

    cutoffs = {
        "tick_0_start": resolve_tick_start(system, 0),
        "after_dog_event": resolve_at_event(system, dog.input_event_id),
        "tick_2_start": tick_two_start,
        "tick_2_end": resolve_tick_end(system, 2),
    }
    views = {}
    for name, cutoff in cutoffs.items():
        historical = view_at(system, cutoff)
        views[name] = {
            "event_count": len(historical.ledger.events),
            "tick": historical.cognitive_time.current_tick,
            "facts": sorted(f"{fact.subject}:{fact.relation}:{fact.object}"
                            for fact in historical.knowledge.facts),
        }

    open_tail_system = LearningUnderstandingSystem(
        replay_prefix(system, tick_two_open_tail_count),
        individual_id=system.individual_id,
    )
    try:
        resolve_tick_end(open_tail_system, 2)
        open_tail_rejected = False
    except UnclosedTickError:
        open_tail_rejected = True

    return {
        "cutoff_views": views,
        "tick_0_end_event_count": tick_zero_after_dog,
        "tick_2_end_closing_event_id": cutoffs["tick_2_end"]["closing_event_id"],
        "event_cutoff_includes_target": (
            views["after_dog_event"]["event_count"]
            > system.ledger.get(dog.input_event_id).sequence
        ),
        "tick_2_start_excludes_later_bird": (
            "鸟:属于:动物" not in views["tick_2_start"]["facts"]
        ),
        "tick_2_end_includes_bird": (
            "鸟:属于:动物" in views["tick_2_end"]["facts"]
        ),
        "unclosed_tick_end_rejected": open_tail_rejected,
        "source_event_ids": {
            "cat_input": cat.input_event_id,
            "dog_input": dog.input_event_id,
            "bird_input": bird.input_event_id,
        },
        "interpretation": (
            "AT_EVENT includes the named event; AT_TICK_START is the prefix "
            "immediately after explicit entry; AT_TICK_END is retrospective and "
            "requires a later advance event as its closing boundary."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True))
