"""Prototype 126: input-driven activation and explicit candidate feedback.

All candidate knowledge and semantic relations are supplied by the experiment
fixture. This prototype tests orchestration and traceability, not autonomous
semantic discovery or learning.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable

from nca.language_understanding import ChineseLexicon


PROVENANCE_TYPES = {
    "learned_from_text", "perceptual_record", "external_description",
    "episode_memory", "internal_inference",
}
RELATION_TYPES = {
    "SUPPLEMENTS", "CONSTRAINS", "CONFLICTS", "BINDS_ATTRIBUTE", "ROLE_MATCH",
}


@dataclass(frozen=True)
class Candidate:
    candidate_id: str
    kind: str
    content: str
    trigger_surfaces: tuple[str, ...]
    provenance_type: str
    provenance_ref: str

    def __post_init__(self) -> None:
        if not all((self.candidate_id, self.kind, self.content, self.provenance_ref)):
            raise ValueError("candidate identity, kind, content and provenance_ref are required")
        if not self.trigger_surfaces or any(not item for item in self.trigger_surfaces):
            raise ValueError("each candidate needs non-empty trigger surfaces")
        if self.provenance_type not in PROVENANCE_TYPES:
            raise ValueError(f"unsupported provenance_type: {self.provenance_type}")


@dataclass(frozen=True)
class FeedbackRelation:
    source_id: str
    target_id: str
    relation_type: str
    rationale: str

    def __post_init__(self) -> None:
        if not all((self.source_id, self.target_id, self.rationale)):
            raise ValueError("relation endpoints and rationale are required")
        if self.relation_type not in RELATION_TYPES:
            raise ValueError(f"unsupported relation_type: {self.relation_type}")


class DivergentUnderstanding:
    """A bounded, auditable executor over explicitly supplied candidates/edges."""

    def __init__(
        self,
        candidates: Iterable[Candidate],
        relations: Iterable[FeedbackRelation],
        lexicon: ChineseLexicon | None = None,
    ) -> None:
        candidate_list = tuple(candidates)
        relation_list = tuple(relations)
        ids = [item.candidate_id for item in candidate_list]
        if len(ids) != len(set(ids)):
            raise ValueError("candidate_id values must be unique")
        known = set(ids)
        for relation in relation_list:
            if relation.source_id not in known or relation.target_id not in known:
                raise ValueError("feedback relation references an unknown candidate")
        self.candidates = {item.candidate_id: item for item in candidate_list}
        self.relations = tuple(sorted(
            relation_list,
            key=lambda item: (item.source_id, item.relation_type, item.target_id, item.rationale),
        ))
        self.lexicon = lexicon or ChineseLexicon()

    def run(self, text: str, *, feedback: bool = True, max_iterations: int = 4) -> dict:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string")
        if not isinstance(max_iterations, int) or max_iterations < 0:
            raise ValueError("max_iterations must be a non-negative integer")

        original = text.strip()
        tokens = self.lexicon.scan(original)
        activated: dict[str, dict] = {}
        activation_log: list[dict] = []
        for candidate in sorted(self.candidates.values(), key=lambda item: item.candidate_id):
            matched = tuple(
                surface for surface in candidate.trigger_surfaces
                if surface in original
            )
            if matched:
                activated[candidate.candidate_id] = {
                    "candidate_id": candidate.candidate_id,
                    "activation": "INPUT_TRIGGERED",
                    "matched_surfaces": list(matched),
                    "provenance_type": candidate.provenance_type,
                    "provenance_ref": candidate.provenance_ref,
                }
                activation_log.append({
                    "iteration": 0,
                    "candidate_id": candidate.candidate_id,
                    "via": "INPUT",
                    "matched_surfaces": list(matched),
                    "reason": "An explicit candidate trigger surface occurs in the input.",
                })

        applied: set[tuple[str, str, str, str]] = set()
        feedback_log: list[dict] = []
        bindings: list[dict] = []
        conflicts: list[dict] = []
        constraints: list[dict] = []
        iteration = 0

        if feedback:
            frontier = set(activated)
            while frontier and iteration < max_iterations:
                iteration += 1
                next_frontier: set[str] = set()
                for relation in self.relations:
                    if relation.source_id not in frontier:
                        continue
                    key = (relation.source_id, relation.target_id,
                           relation.relation_type, relation.rationale)
                    if key in applied:
                        continue
                    applied.add(key)
                    target = self.candidates[relation.target_id]
                    was_active = relation.target_id in activated
                    if not was_active:
                        activated[relation.target_id] = {
                            "candidate_id": relation.target_id,
                            "activation": "FEEDBACK_ACTIVATED",
                            "matched_surfaces": [],
                            "provenance_type": target.provenance_type,
                            "provenance_ref": target.provenance_ref,
                        }
                        next_frontier.add(relation.target_id)
                        activation_log.append({
                            "iteration": iteration,
                            "candidate_id": relation.target_id,
                            "via": relation.relation_type,
                            "from_candidate_id": relation.source_id,
                            "reason": relation.rationale,
                        })
                    item = {
                        "iteration": iteration,
                        "source_id": relation.source_id,
                        "target_id": relation.target_id,
                        "relation_type": relation.relation_type,
                        "rationale": relation.rationale,
                        "target_was_already_active": was_active,
                    }
                    feedback_log.append(item)
                    if relation.relation_type == "BINDS_ATTRIBUTE":
                        bindings.append({
                            "object_candidate_id": relation.target_id,
                            "attribute_candidate_id": relation.source_id,
                            "rationale": relation.rationale,
                        })
                    elif relation.relation_type == "CONFLICTS":
                        conflicts.append({
                            "candidate_ids": [relation.source_id, relation.target_id],
                            "rationale": relation.rationale,
                            "resolution": "UNRESOLVED",
                        })
                    elif relation.relation_type == "CONSTRAINS":
                        constraints.append({
                            "constraining_candidate_id": relation.source_id,
                            "constrained_candidate_id": relation.target_id,
                            "rationale": relation.rationale,
                        })
                frontier = next_frontier

        active_candidates = [
            {
                **asdict(self.candidates[candidate_id]),
                "activation": activated[candidate_id]["activation"],
                "matched_surfaces": activated[candidate_id]["matched_surfaces"],
            }
            for candidate_id in sorted(activated)
        ]
        return {
            "input": original,
            "tokens": [asdict(token) for token in tokens],
            "unknown_segments": [token.surface for token in tokens if token.category == "UNKNOWN"],
            "active_candidates": active_candidates,
            "activation_log": activation_log,
            "feedback_log": feedback_log,
            "bindings": bindings,
            "conflicts": conflicts,
            "constraints": constraints,
            "iterations": iteration,
            "iteration_budget": max_iterations,
            "budget_exhausted": bool(feedback and iteration == max_iterations and
                                     any(r.source_id in frontier for r in self.relations)),
            "interpretation_boundary": (
                "Candidate knowledge and feedback relations are experiment-supplied; "
                "the result demonstrates bounded execution and traceability, not autonomous discovery."
            ),
        }


def apple_fixture() -> DivergentUnderstanding:
    """Small fixture; every non-input item is explicitly pre-supplied knowledge."""
    candidates = (
        Candidate("apple", "OBJECT", "苹果这一对象", ("苹果",),
                  "learned_from_text", "fixture:lexical-object-01"),
        Candidate("apple_visual", "ATTRIBUTE", "曾记录的苹果外观描述", ("苹果",),
                  "perceptual_record", "fixture:visual-record-01"),
        Candidate("apple_flavor", "DESCRIPTION", "关于苹果味道的外部描述", ("苹果",),
                  "external_description", "fixture:external-flavor-01"),
        Candidate("apple_episode", "EPISODE", "一次与苹果有关的既有经历", ("苹果",),
                  "episode_memory", "fixture:episode-apple-01"),
        Candidate("green", "ATTRIBUTE", "绿色", ("绿色",),
                  "perceptual_record", "fixture:green-observation-01"),
        Candidate("red_generalization", "GENERALIZATION", "既有样本中苹果常呈红色",
                  ("苹果",), "learned_from_text", "fixture:red-sample-summary-01"),
        Candidate("eat_event", "EVENT", "输入描述了吃这一事件", ("吃",),
                  "learned_from_text", "fixture:event-pattern-01"),
        Candidate("speaker", "PARTICIPANT", "我（说话者）", ("我",),
                  "learned_from_text", "fixture:pronoun-entry-01"),
    )
    relations = (
        FeedbackRelation("apple_visual", "apple", "SUPPLEMENTS",
                         "外观记录补充对象候选的属性信息。"),
        FeedbackRelation("apple_flavor", "apple", "SUPPLEMENTS",
                         "外部味觉描述补充对象相关描述，但不是机器亲身味觉。"),
        FeedbackRelation("apple_episode", "apple", "SUPPLEMENTS",
                         "既有经历提供与对象有关的情境信息。"),
        FeedbackRelation("green", "apple", "BINDS_ATTRIBUTE",
                         "当前输入中的绿色属性修饰苹果对象。"),
        FeedbackRelation("green", "red_generalization", "CONFLICTS",
                         "当前绿色属性与既有红色概括存在表面冲突，不能直接覆盖旧认识。"),
        FeedbackRelation("eat_event", "apple", "ROLE_MATCH",
                         "事件候选的对象角色与苹果对象候选匹配。"),
        FeedbackRelation("eat_event", "speaker", "ROLE_MATCH",
                         "事件候选的施事角色与说话者候选匹配。"),
    )
    return DivergentUnderstanding(candidates, relations)


def run_experiment() -> dict:
    model = apple_fixture()
    cases = ("苹果", "绿色的苹果", "我吃了一个苹果")
    return {
        text: {
            "lexical_only": {
                "tokens": [asdict(token) for token in model.lexicon.scan(text)]
            },
            "activation_without_feedback": model.run(text, feedback=False),
            "feedback_organized": model.run(text, feedback=True),
        }
        for text in cases
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2))
