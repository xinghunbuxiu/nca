"""Append-only lifecycle archive for independently tracked dialogue repair episodes.

This module records repair evidence and state transitions. It does not infer
which proposition a speaker intended to correct; callers must supply grounded
turn IDs and exact candidate references.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any


_TERMINAL = {"COMPLETED", "ABANDONED"}
_ALLOWED = {
    "OPEN": {"TARGETS_IDENTIFIED", "NEEDS_REPLACEMENT", "AMBIGUOUS", "NO_CHANGE", "ABANDONED", "COMPLETED"},
    "TARGETS_IDENTIFIED": {"NEEDS_REPLACEMENT", "AMBIGUOUS", "NO_CHANGE", "ABANDONED", "COMPLETED"},
    "NEEDS_REPLACEMENT": {"TARGETS_IDENTIFIED", "AMBIGUOUS", "NO_CHANGE", "ABANDONED", "COMPLETED"},
    "AMBIGUOUS": {"TARGETS_IDENTIFIED", "NEEDS_REPLACEMENT", "AMBIGUOUS", "NO_CHANGE", "COMPLETED", "ABANDONED"},
    "NO_CHANGE": {"TARGETS_IDENTIFIED", "NEEDS_REPLACEMENT", "AMBIGUOUS", "NO_CHANGE", "COMPLETED", "ABANDONED"},
}


class RepairEpisodeRegistry:
    """Append-only repair episode/event store with strict snapshot validation."""

    def __init__(self, session_id: str, episodes: list[dict[str, Any]] | None = None,
                 events: list[dict[str, Any]] | None = None) -> None:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be a non-empty string")
        self.session_id = session_id
        self.episodes = deepcopy(episodes or [])
        self.events = deepcopy(events or [])
        self._validate()

    def _append_event(self, episode_id: str, status: str, payload: dict[str, Any]) -> dict[str, Any]:
        event = {
            "event_id": f"{self.session_id}:repair-event:{len(self.events) + 1}",
            "sequence": len(self.events) + 1,
            "episode_id": episode_id,
            "status": status,
            "payload": deepcopy(payload),
        }
        self.events.append(event)
        return event

    def open(self, cue_turn_id: str, cue_text: str, cue_trace: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(cue_turn_id, str) or not cue_turn_id:
            raise ValueError("cue_turn_id must be a non-empty string")
        if not isinstance(cue_text, str) or not cue_text:
            raise ValueError("cue_text must be a non-empty string")
        if not isinstance(cue_trace, dict) or "CORRECTION" not in cue_trace.get("labels", []):
            raise ValueError("cue_trace must contain a correction cue")
        if any(item["cue_turn_id"] == cue_turn_id for item in self.episodes):
            raise ValueError("cue turn already has a repair episode")
        episode_id = f"{self.session_id}:repair:{len(self.episodes) + 1}"
        episode = {
            "episode_id": episode_id,
            "cue_turn_id": cue_turn_id,
            "cue_text": cue_text,
            "cue_trace": deepcopy(cue_trace),
            "status": "OPEN",
            "candidate_target_refs": [],
            "replacement_turn_id": None,
            "replacement_evidence": None,
            "event_ids": [],
        }
        self.episodes.append(episode)
        event = self._append_event(episode_id, "OPEN", {
            "cue_turn_id": cue_turn_id, "cue_text": cue_text, "cue_trace": cue_trace,
        })
        episode["event_ids"].append(event["event_id"])
        return deepcopy(episode)

    def transition(self, episode_id: str, status: str, *,
                   candidate_target_refs: list[dict[str, Any]] | None = None,
                   replacement_turn_id: str | None = None,
                   replacement_evidence: str | None = None,
                   rationale: str | None = None) -> dict[str, Any]:
        episode = self._get(episode_id)
        if episode["status"] in _TERMINAL:
            raise ValueError("terminal repair episode cannot transition")
        if status not in _ALLOWED.get(episode["status"], set()):
            raise ValueError("invalid repair episode state transition")
        refs = deepcopy(candidate_target_refs if candidate_target_refs is not None
                        else episode["candidate_target_refs"])
        if not isinstance(refs, list) or any(not isinstance(ref, dict) or not ref for ref in refs):
            raise ValueError("candidate target refs must be non-empty reference objects")
        if status == "COMPLETED":
            if not isinstance(replacement_turn_id, str) or not replacement_turn_id:
                raise ValueError("completed repair requires replacement_turn_id")
            if not isinstance(replacement_evidence, str) or not replacement_evidence:
                raise ValueError("completed repair requires replacement_evidence")
            if len(refs) != 1:
                raise ValueError("completed repair requires exactly one target reference")
        elif replacement_turn_id is not None or replacement_evidence is not None:
            raise ValueError("replacement evidence is only valid for completed repairs")
        if status == "AMBIGUOUS" and len(refs) < 2:
            raise ValueError("ambiguous repair requires at least two target references")
        if status == "TARGETS_IDENTIFIED" and len(refs) != 1:
            raise ValueError("target identification requires exactly one target reference")
        if rationale is not None and not isinstance(rationale, str):
            raise ValueError("rationale must be a string")
        payload = {
            "candidate_target_refs": refs,
            "replacement_turn_id": replacement_turn_id,
            "replacement_evidence": replacement_evidence,
            "rationale": rationale,
        }
        event = self._append_event(episode_id, status, payload)
        episode["status"] = status
        episode["candidate_target_refs"] = refs
        if status == "COMPLETED":
            episode["replacement_turn_id"] = replacement_turn_id
            episode["replacement_evidence"] = replacement_evidence
        episode["event_ids"].append(event["event_id"])
        return deepcopy(episode)

    def _get(self, episode_id: str) -> dict[str, Any]:
        matches = [item for item in self.episodes if item["episode_id"] == episode_id]
        if len(matches) != 1:
            raise ValueError("repair episode not found")
        return matches[0]

    def pending(self) -> list[dict[str, Any]]:
        return [deepcopy(item) for item in self.episodes if item["status"] not in _TERMINAL]

    def snapshot(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "session_id": self.session_id,
            "episodes": deepcopy(self.episodes),
            "events": deepcopy(self.events),
        }

    def _validate(self) -> None:
        if not isinstance(self.episodes, list) or not isinstance(self.events, list):
            raise ValueError("repair registry collections must be lists")
        episode_keys = {
            "episode_id", "cue_turn_id", "cue_text", "cue_trace", "status",
            "candidate_target_refs", "replacement_turn_id", "replacement_evidence",
            "event_ids",
        }
        event_keys = {"event_id", "sequence", "episode_id", "status", "payload"}
        episode_ids = []
        for episode in self.episodes:
            if not isinstance(episode, dict) or set(episode) != episode_keys:
                raise ValueError("invalid repair episode record")
            episode_ids.append(episode["episode_id"])
        if len(set(episode_ids)) != len(episode_ids):
            raise ValueError("repair episode IDs must be unique")
        event_ids = []
        for event in self.events:
            if not isinstance(event, dict) or set(event) != event_keys:
                raise ValueError("invalid repair lifecycle event")
            event_ids.append(event["event_id"])
        if len(set(event_ids)) != len(event_ids):
            raise ValueError("repair event IDs must be unique")
        episode_id_set = set(episode_ids)
        event_by_id = {item["event_id"]: item for item in self.events}
        for index, event in enumerate(self.events, 1):
            if (event["sequence"] != index
                    or event["event_id"] != f"{self.session_id}:repair-event:{index}"
                    or event["episode_id"] not in episode_id_set
                    or not isinstance(event["payload"], dict)):
                raise ValueError("repair event sequence or ownership is invalid")
        for index, episode in enumerate(self.episodes, 1):
            if episode["episode_id"] != f"{self.session_id}:repair:{index}":
                raise ValueError("repair episode ID does not match registry sequence")
            if episode["status"] not in _ALLOWED and episode["status"] not in _TERMINAL:
                raise ValueError("unknown repair episode status")
            if not isinstance(episode["cue_turn_id"], str) or not episode["cue_turn_id"]:
                raise ValueError("repair episode cue turn is required")
            if not isinstance(episode["cue_text"], str) or not episode["cue_text"]:
                raise ValueError("repair episode cue text is required")
            trace = episode["cue_trace"]
            if not isinstance(trace, dict) or "CORRECTION" not in trace.get("labels", []):
                raise ValueError("repair episode cue trace is invalid")
            refs = episode["candidate_target_refs"]
            if not isinstance(refs, list) or any(not isinstance(ref, dict) or not ref for ref in refs):
                raise ValueError("repair episode candidate references are invalid")
            if episode["status"] == "COMPLETED":
                if (len(refs) != 1 or not isinstance(episode["replacement_turn_id"], str)
                        or not episode["replacement_turn_id"]
                        or not isinstance(episode["replacement_evidence"], str)
                        or not episode["replacement_evidence"]):
                    raise ValueError("completed repair episode lacks unique target or replacement evidence")
            elif episode["replacement_turn_id"] is not None or episode["replacement_evidence"] is not None:
                raise ValueError("non-completed repair episode cannot carry replacement evidence")
            ids = episode["event_ids"]
            if not isinstance(ids, list) or not ids:
                raise ValueError("repair episode must reference lifecycle events")
            owned_events = [event for event in self.events if event["episode_id"] == episode["episode_id"]]
            expected_ids = [event["event_id"] for event in owned_events]
            if ids != expected_ids:
                raise ValueError("repair episode event history is inconsistent")
            if any(event_by_id.get(event_id) is None for event_id in ids):
                raise ValueError("repair episode references a missing lifecycle event")
            if owned_events[0]["status"] != "OPEN":
                raise ValueError("repair episode history must begin with OPEN")
            for previous, current in zip(owned_events, owned_events[1:]):
                if current["status"] not in _ALLOWED.get(previous["status"], set()):
                    raise ValueError("repair episode contains an invalid lifecycle transition")
            for event_index, event in enumerate(owned_events):
                payload = event["payload"]
                if event_index == 0:
                    if (set(payload) != {"cue_turn_id", "cue_text", "cue_trace"}
                            or payload["cue_turn_id"] != episode["cue_turn_id"]
                            or payload["cue_text"] != episode["cue_text"]
                            or payload["cue_trace"] != episode["cue_trace"]):
                        raise ValueError("repair episode cue evidence diverges from its opening event")
                else:
                    if set(payload) != {
                        "candidate_target_refs", "replacement_turn_id",
                        "replacement_evidence", "rationale",
                    }:
                        raise ValueError("invalid repair lifecycle event payload")
                    if (not isinstance(payload["candidate_target_refs"], list)
                            or any(not isinstance(ref, dict) or not ref
                                   for ref in payload["candidate_target_refs"])):
                        raise ValueError("invalid lifecycle candidate target references")
                    if event["status"] == "COMPLETED":
                        if (len(payload["candidate_target_refs"]) != 1
                                or payload["replacement_turn_id"] != episode["replacement_turn_id"]
                                or payload["replacement_evidence"] != episode["replacement_evidence"]):
                            raise ValueError("completion event diverges from episode replacement evidence")
                    elif payload["replacement_turn_id"] is not None or payload["replacement_evidence"] is not None:
                        raise ValueError("non-completion event cannot carry replacement evidence")
            last = owned_events[-1]
            if last["status"] != episode["status"]:
                raise ValueError("repair episode current state does not match event history")
            if last["status"] != "OPEN" and last["payload"].get("candidate_target_refs") != refs:
                raise ValueError("repair episode candidates diverge from final lifecycle event")

    @classmethod
    def restore(cls, payload: dict[str, Any]) -> "RepairEpisodeRegistry":
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            raise ValueError("unsupported repair registry snapshot schema")
        return cls(payload.get("session_id"), payload.get("episodes"), payload.get("events"))
