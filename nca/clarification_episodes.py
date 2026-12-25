"""Append-only lifecycle archive for ambiguous dialogue clarifications.

The registry records explicit state transitions and evidence anchors. It does not
resolve references or infer whether a new utterance is a clarification.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any


_TERMINAL = {"RESOLVED", "SUPERSEDED", "ABANDONED"}
_ALLOWED = {"OPEN": _TERMINAL}


class ClarificationEpisodeRegistry:
    """Session-scoped append-only clarification episodes and lifecycle events."""

    def __init__(self, session_id: str, episodes: list[dict[str, Any]] | None = None,
                 events: list[dict[str, Any]] | None = None) -> None:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be a non-empty string")
        self.session_id = session_id
        self.episodes = deepcopy(episodes or [])
        self.events = deepcopy(events or [])
        self._validate()

    def _append_event(self, episode_id: str, status: str,
                      payload: dict[str, Any]) -> dict[str, Any]:
        event = {
            "event_id": f"{self.session_id}:clarification-event:{len(self.events) + 1}",
            "sequence": len(self.events) + 1,
            "episode_id": episode_id,
            "status": status,
            "payload": deepcopy(payload),
        }
        self.events.append(event)
        return event

    def open(self, cue_turn_id: str, original_question: str,
             candidate_subjects: list[str]) -> dict[str, Any]:
        if not isinstance(cue_turn_id, str) or not cue_turn_id:
            raise ValueError("cue_turn_id must be a non-empty string")
        if not isinstance(original_question, str) or not original_question:
            raise ValueError("original_question must be a non-empty string")
        if (not isinstance(candidate_subjects, list)
                or any(not isinstance(item, str) or not item.strip()
                       for item in candidate_subjects)
                or len(set(candidate_subjects)) != len(candidate_subjects)):
            raise ValueError("candidate_subjects must be unique non-empty strings")
        if any(item["cue_turn_id"] == cue_turn_id for item in self.episodes):
            raise ValueError("clarification cue turn already has an episode")
        episode_id = f"{self.session_id}:clarification:{len(self.episodes) + 1}"
        episode = {
            "episode_id": episode_id,
            "cue_turn_id": cue_turn_id,
            "original_question": original_question,
            "candidate_subjects": list(candidate_subjects),
            "status": "OPEN",
            "transition_turn_id": None,
            "reason": None,
            "event_ids": [],
        }
        self.episodes.append(episode)
        event = self._append_event(episode_id, "OPEN", {
            "cue_turn_id": cue_turn_id,
            "original_question": original_question,
            "candidate_subjects": list(candidate_subjects),
        })
        episode["event_ids"].append(event["event_id"])
        return deepcopy(episode)

    def transition(self, episode_id: str, status: str, *,
                   transition_turn_id: str, reason: str | None = None) -> dict[str, Any]:
        episode = self._get(episode_id)
        if episode["status"] in _TERMINAL:
            raise ValueError("terminal clarification episode cannot transition")
        if status not in _ALLOWED.get(episode["status"], set()):
            raise ValueError("invalid clarification episode state transition")
        if not isinstance(transition_turn_id, str) or not transition_turn_id:
            raise ValueError("transition_turn_id must be a non-empty string")
        if reason is not None and not isinstance(reason, str):
            raise ValueError("reason must be a string")
        payload = {
            "cue_turn_id": episode["cue_turn_id"],
            "original_question": episode["original_question"],
            "candidate_subjects": list(episode["candidate_subjects"]),
            "transition_turn_id": transition_turn_id,
            "reason": reason,
        }
        event = self._append_event(episode_id, status, payload)
        episode["status"] = status
        episode["transition_turn_id"] = transition_turn_id
        episode["reason"] = reason
        episode["event_ids"].append(event["event_id"])
        return deepcopy(episode)

    def _get(self, episode_id: str) -> dict[str, Any]:
        matches = [item for item in self.episodes if item["episode_id"] == episode_id]
        if len(matches) != 1:
            raise ValueError("clarification episode not found")
        return matches[0]

    def get_open_for_cue(self, cue_turn_id: str) -> dict[str, Any] | None:
        matches = [item for item in self.episodes
                   if item["cue_turn_id"] == cue_turn_id and item["status"] == "OPEN"]
        if len(matches) > 1:
            raise ValueError("multiple open clarification episodes share one cue")
        return deepcopy(matches[0]) if matches else None

    def pending(self) -> list[dict[str, Any]]:
        return [deepcopy(item) for item in self.episodes if item["status"] == "OPEN"]

    def snapshot(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "session_id": self.session_id,
            "episodes": deepcopy(self.episodes),
            "events": deepcopy(self.events),
        }

    @classmethod
    def restore(cls, payload: dict[str, Any]) -> "ClarificationEpisodeRegistry":
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            raise ValueError("unsupported clarification registry snapshot schema")
        return cls(payload.get("session_id"), payload.get("episodes"), payload.get("events"))

    def _validate(self) -> None:
        if not isinstance(self.episodes, list) or not isinstance(self.events, list):
            raise ValueError("clarification registry collections must be lists")
        episode_keys = {
            "episode_id", "cue_turn_id", "original_question", "candidate_subjects",
            "status", "transition_turn_id", "reason", "event_ids",
        }
        event_keys = {"event_id", "sequence", "episode_id", "status", "payload"}
        ids = []
        for index, episode in enumerate(self.episodes, 1):
            if not isinstance(episode, dict) or set(episode) != episode_keys:
                raise ValueError("invalid clarification episode record")
            expected = f"{self.session_id}:clarification:{index}"
            if episode["episode_id"] != expected:
                raise ValueError("clarification episode IDs must be contiguous and session-scoped")
            if not isinstance(episode["cue_turn_id"], str) or not episode["cue_turn_id"]:
                raise ValueError("clarification cue turn ID must be non-empty")
            if not isinstance(episode["original_question"], str) or not episode["original_question"]:
                raise ValueError("clarification original question must be non-empty")
            candidates = episode["candidate_subjects"]
            if (not isinstance(candidates, list)
                    or any(not isinstance(x, str) or not x.strip() for x in candidates)
                    or len(set(candidates)) != len(candidates)):
                raise ValueError("invalid clarification candidate subjects")
            ids.append(episode["episode_id"])
        if len({item["cue_turn_id"] for item in self.episodes}) != len(self.episodes):
            raise ValueError("clarification cue turns must be unique")
        by_id = {item["episode_id"]: item for item in self.episodes}
        history = {key: [] for key in by_id}
        for index, event in enumerate(self.events, 1):
            if not isinstance(event, dict) or set(event) != event_keys:
                raise ValueError("invalid clarification lifecycle event")
            expected_id = f"{self.session_id}:clarification-event:{index}"
            if (event["event_id"] != expected_id or event["sequence"] != index
                    or isinstance(event["sequence"], bool)):
                raise ValueError("clarification event sequence or ID is invalid")
            episode_id = event["episode_id"]
            if episode_id not in by_id:
                raise ValueError("clarification event references an unknown episode")
            if not isinstance(event["payload"], dict):
                raise ValueError("clarification event payload must be an object")
            history[episode_id].append(event)
        for episode_id, episode in by_id.items():
            events = history[episode_id]
            if not events or events[0]["status"] != "OPEN":
                raise ValueError("clarification episode must begin with OPEN")
            if len(events) not in (1, 2):
                raise ValueError("clarification episode has invalid lifecycle history")
            first = events[0]
            first_payload = {
                "cue_turn_id": episode["cue_turn_id"],
                "original_question": episode["original_question"],
                "candidate_subjects": episode["candidate_subjects"],
            }
            if first["payload"] != first_payload:
                raise ValueError("clarification opening evidence diverges from episode")
            expected_event_ids = [item["event_id"] for item in events]
            if episode["event_ids"] != expected_event_ids:
                raise ValueError("clarification episode event references are inconsistent")
            if len(events) == 1:
                if (episode["status"] != "OPEN" or episode["transition_turn_id"] is not None
                        or episode["reason"] is not None):
                    raise ValueError("clarification current state diverges from event history")
            else:
                last = events[1]
                if last["status"] not in _TERMINAL:
                    raise ValueError("invalid clarification lifecycle transition")
                expected_payload = {
                    **first_payload,
                    "transition_turn_id": episode["transition_turn_id"],
                    "reason": episode["reason"],
                }
                if (last["payload"] != expected_payload
                        or episode["status"] != last["status"]
                        or not isinstance(episode["transition_turn_id"], str)
                        or not episode["transition_turn_id"]):
                    raise ValueError("clarification transition evidence diverges from episode")
